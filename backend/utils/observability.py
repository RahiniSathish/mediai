"""
Observability and Monitoring for Multi-Agent System
Structured logging, metrics, and tracing
"""
import structlog
import time
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from functools import wraps
try:
    from prometheus_client import Counter, Histogram, Gauge
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    # Create dummy classes if prometheus not available
    class Counter:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def inc(self, *args): pass
    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def observe(self, *args): pass
    class Gauge:
        def __init__(self, *args, **kwargs): 
            self._value = {"value": 0}
        def inc(self, *args): self._value["value"] += 1
        def dec(self, *args): self._value["value"] = max(0, self._value["value"] - 1)
import json

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Prometheus metrics
agent_execution_counter = Counter(
    'agent_executions_total',
    'Total number of agent executions',
    ['agent_name', 'status']
)

agent_execution_duration = Histogram(
    'agent_execution_duration_seconds',
    'Agent execution duration in seconds',
    ['agent_name']
)

orchestrator_queries = Counter(
    'orchestrator_queries_total',
    'Total number of orchestrator queries',
    ['status']
)

tool_calls_counter = Counter(
    'tool_calls_total',
    'Total number of tool calls',
    ['tool_name', 'status']
)

active_conversations = Gauge(
    'active_conversations',
    'Number of active conversations'
)


def trace_agent_execution(agent_name: str):
    """Decorator to trace agent execution with metrics"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            error = None
            
            try:
                logger.info("Agent execution started", 
                           agent=agent_name,
                           args=str(args)[:200])
                
                result = await func(*args, **kwargs)
                
                duration = time.time() - start_time
                agent_execution_duration.labels(agent_name=agent_name).observe(duration)
                agent_execution_counter.labels(agent_name=agent_name, status="success").inc()
                
                logger.info("Agent execution completed",
                           agent=agent_name,
                           duration=duration,
                           status="success")
                
                return result
                
            except Exception as e:
                status = "failed"
                error = str(e)
                duration = time.time() - start_time
                
                agent_execution_duration.labels(agent_name=agent_name).observe(duration)
                agent_execution_counter.labels(agent_name=agent_name, status="failed").inc()
                
                logger.error("Agent execution failed",
                            agent=agent_name,
                            duration=duration,
                            error=str(e),
                            status="failed")
                
                raise
        
        return wrapper
    return decorator


def trace_tool_call(tool_name: str):
    """Decorator to trace tool calls"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            
            try:
                logger.debug("Tool call started", tool=tool_name)
                result = func(*args, **kwargs)
                tool_calls_counter.labels(tool_name=tool_name, status="success").inc()
                logger.debug("Tool call completed", tool=tool_name, duration=time.time() - start_time)
                return result
            except Exception as e:
                status = "failed"
                tool_calls_counter.labels(tool_name=tool_name, status="failed").inc()
                logger.error("Tool call failed", tool=tool_name, error=str(e))
                raise
        
        return wrapper
    return decorator


class AgentTracer:
    """Tracer for agent execution with context management"""
    
    def __init__(self, agent_name: str, conversation_id: Optional[str] = None):
        self.agent_name = agent_name
        self.conversation_id = conversation_id
        self.start_time = None
        self.context = {}
    
    def __enter__(self):
        self.start_time = time.time()
        logger.info("Agent trace started",
                   agent=self.agent_name,
                   conversation_id=self.conversation_id)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        
        if exc_type is None:
            status = "success"
            agent_execution_counter.labels(agent_name=self.agent_name, status="success").inc()
            logger.info("Agent trace completed",
                       agent=self.agent_name,
                       duration=duration,
                       conversation_id=self.conversation_id,
                       status="success")
        else:
            status = "failed"
            agent_execution_counter.labels(agent_name=self.agent_name, status="failed").inc()
            logger.error("Agent trace failed",
                        agent=self.agent_name,
                        duration=duration,
                        conversation_id=self.conversation_id,
                        error=str(exc_val),
                        status="failed")
        
        agent_execution_duration.labels(agent_name=self.agent_name).observe(duration)
        return False
    
    def add_context(self, key: str, value: Any):
        """Add context to trace"""
        self.context[key] = value
        logger.debug("Trace context updated",
                    agent=self.agent_name,
                    key=key,
                    value=str(value)[:200])


def log_query_start(query: str, conversation_id: str):
    """Log query processing start"""
    orchestrator_queries.labels(status="started").inc()
    active_conversations.inc()
    logger.info("Query processing started",
               query=query[:200],
               conversation_id=conversation_id)


def log_query_complete(conversation_id: str, status: str = "success", error: Optional[str] = None):
    """Log query processing completion"""
    orchestrator_queries.labels(status=status).inc()
    active_conversations.dec()
    
    if status == "success":
        logger.info("Query processing completed",
                   conversation_id=conversation_id,
                   status=status)
    else:
        logger.error("Query processing failed",
                    conversation_id=conversation_id,
                    status=status,
                    error=error)


def log_tool_usage(tool_name: str, agent_name: str, success: bool, duration: float):
    """Log tool usage"""
    status = "success" if success else "failed"
    tool_calls_counter.labels(tool_name=tool_name, status=status).inc()
    
    logger.debug("Tool usage",
                tool=tool_name,
                agent=agent_name,
                success=success,
                duration=duration)


class ExecutionLogger:
    """Structured execution logger for agent workflows"""
    
    def __init__(self, conversation_id: str):
        self.conversation_id = conversation_id
        self.logs = []
    
    def log_step(self, step: int, agent: str, status: str, **kwargs):
        """Log a workflow step"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "step": step,
            "agent": agent,
            "status": status,
            "conversation_id": self.conversation_id,
            **kwargs
        }
        self.logs.append(log_entry)
        
        if status == "success":
            logger.info("Workflow step completed", **log_entry)
        else:
            logger.error("Workflow step failed", **log_entry)
    
    def get_logs(self) -> list:
        """Get all logs"""
        return self.logs
    
    def export_logs(self) -> str:
        """Export logs as JSON"""
        return json.dumps(self.logs, indent=2)


def get_metrics_summary() -> Dict[str, Any]:
    """Get summary of all metrics"""
    # This would typically query Prometheus or your metrics backend
    try:
        active_count = active_conversations._value.get() if hasattr(active_conversations, '_value') else 0
    except:
        active_count = 0
    
    return {
        "agent_executions": "Use Prometheus /metrics endpoint",
        "tool_calls": "Use Prometheus /metrics endpoint",
        "active_conversations": active_count,
        "note": "Full metrics available at /metrics endpoint"
    }

