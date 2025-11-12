"""
WebSocket server for live metrics streaming
"""
from fastapi import WebSocket, WebSocketDisconnect
from typing import List, Dict
import asyncio
import json
from datetime import datetime
import structlog

logger = structlog.get_logger()


class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("WebSocket client connected", total_connections=len(self.active_connections))
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("WebSocket client disconnected", total_connections=len(self.active_connections))
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error("Error sending WebSocket message", error=str(e))
            self.disconnect(websocket)
    
    async def broadcast(self, event: str, data: dict):
        """Broadcast message to all connected clients"""
        if not self.active_connections:
            return
        
        message = {
            "event": event,
            "data": data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error("Error broadcasting to client", error=str(e))
                disconnected.append(connection)
        
        # Remove disconnected clients
        for conn in disconnected:
            self.disconnect(conn)


# Global connection manager
manager = ConnectionManager()


async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and handle client messages
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                # Handle client subscriptions or requests
                if message.get("action") == "subscribe":
                    logger.info("Client subscribed", event=message.get("event"))
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error("WebSocket error", error=str(e))
        manager.disconnect(websocket)


async def metrics_broadcaster():
    """
    Background task that periodically broadcasts metrics to all connected clients
    Runs every 5 seconds
    Enhanced with critical alerts, active insights, and safety signals
    """
    from backend.utils.observability import get_metrics_summary
    from backend.database.insight_store import list_insights
    
    # Store previous values for delta calculation
    previous_values = {
        "inquiry_volume": 0,
        "pending_review": 0,
        "safety_signals": 0,
    }
    
    while True:
        try:
            # Get current metrics
            metrics = get_metrics_summary()
            insights_result = list_insights(limit=100, sort_by="created_at", sort_order="DESC")
            total_insights = insights_result.get("total", 0) if isinstance(insights_result, dict) else 0
            insights_list = insights_result.get("insights", []) if isinstance(insights_result, dict) else []
            
            pending_insights = len([i for i in insights_list if i.get("status") == "pending_review"])
            
            # Calculate safety signals (insights with high urgency or safety category)
            safety_signals = len([
                i for i in insights_list 
                if i.get("category") == "Safety" or 
                   i.get("priority", {}).get("urgency") in ["HIGH", "CRITICAL"]
            ])
            
            # Get critical alerts (high urgency insights)
            critical_alerts = [
                {
                    "id": i.get("id"),
                    "title": i.get("title", "Untitled"),
                    "category": i.get("category", "Unknown"),
                    "urgency": i.get("priority", {}).get("urgency", "MEDIUM"),
                    "confidence": i.get("confidence_score", 0),
                    "created_at": i.get("created_at"),
                }
                for i in insights_list[:10]  # Top 10 most recent
                if i.get("priority", {}).get("urgency") in ["HIGH", "CRITICAL"]
            ]
            
            # Get active insights (recent insights with confidence scores)
            active_insights = [
                {
                    "id": i.get("id"),
                    "title": i.get("title", "Untitled"),
                    "category": i.get("category", "Unknown"),
                    "confidence": i.get("confidence_score", 0),
                    "trend": i.get("analytics_results", {}).get("temporal", {}).get("trend", "stable"),
                    "change_percentage": i.get("analytics_results", {}).get("temporal", {}).get("change_percentage", 0),
                    "created_at": i.get("created_at"),
                }
                for i in insights_list[:5]  # Top 5 most recent
            ]
            
            # Calculate deltas
            inquiry_delta = total_insights - previous_values["inquiry_volume"]
            pending_delta = pending_insights - previous_values["pending_review"]
            safety_delta = safety_signals - previous_values["safety_signals"]
            
            # Update previous values
            previous_values["inquiry_volume"] = total_insights
            previous_values["pending_review"] = pending_insights
            previous_values["safety_signals"] = safety_signals
            
            # Calculate percentage changes
            inquiry_pct = (inquiry_delta / previous_values["inquiry_volume"] * 100) if previous_values["inquiry_volume"] > 0 else 0
            pending_pct = (pending_delta / previous_values["pending_review"] * 100) if previous_values["pending_review"] > 0 else 0
            
            # Broadcast dashboard metrics
            await manager.broadcast("dashboard_metrics", {
                "insights_total": total_insights,
                "insights_pending": pending_insights,
                "safety_signals": safety_signals,
                "critical_alerts": critical_alerts,
                "active_insights": active_insights,
                "system_metrics": metrics,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Broadcast individual metric events
            await manager.broadcast("inquiry_volume", {
                "value": total_insights,
                "delta": inquiry_delta,
                "delta_percent": round(inquiry_pct, 1),
            })
            
            await manager.broadcast("pending_review", {
                "value": pending_insights,
                "delta": pending_delta,
                "delta_percent": round(pending_pct, 1),
            })
            
            await manager.broadcast("safety_signals", {
                "value": safety_signals,
                "delta": safety_delta,
                "critical_count": len(critical_alerts),
            })
            
            # Broadcast critical alerts
            if critical_alerts:
                await manager.broadcast("critical_alerts", {
                    "alerts": critical_alerts,
                    "count": len(critical_alerts),
                })
            
            # Broadcast active insights
            if active_insights:
                await manager.broadcast("active_insights", {
                    "insights": active_insights,
                    "count": len(active_insights),
                })
            
        except Exception as e:
            logger.error("Error in metrics broadcaster", error=str(e))
        
        await asyncio.sleep(5)  # Update every 5 seconds

