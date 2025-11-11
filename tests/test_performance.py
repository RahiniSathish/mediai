"""
Comprehensive Performance Test for RAG Search and Multi-Agent System
Tests all components: RAG search, 5 agents, and complete workflow
"""
import asyncio
import sys
import time
from datetime import datetime
sys.path.insert(0, '.')

from backend.agents.langgraph_orchestrator import LangGraphOrchestrator
from backend.services.search_service import semantic_search
from backend.services.analytics_service import (
    analyze_trends,
    analyze_geographic_patterns,
    detect_emerging_trend,
    detect_statistical_anomalies,
    calculate_confidence_score,
    categorize_insight
)

class PerformanceTester:
    def __init__(self):
        self.orchestrator = LangGraphOrchestrator()
        self.results = []
    
    async def test_rag_search(self, query: str, filters: dict = None):
        """Test RAG search functionality"""
        print(f"\n{'='*70}")
        print(f"TEST 1: RAG Search Performance")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        if filters:
            print(f"Filters: {filters}")
        
        start_time = time.time()
        try:
            results = semantic_search(query, filters=filters or {}, top_k=20)
            elapsed = time.time() - start_time
            
            print(f"\n✅ RAG Search Completed")
            print(f"   Time: {elapsed:.3f}s")
            print(f"   Results: {len(results)} inquiries")
            
            if results:
                print(f"\n   Top 3 Results:")
                for i, result in enumerate(results[:3], 1):
                    score = result.get('hybrid_score', result.get('similarity_score', 0))
                    desc = result.get('description', '')[:80]
                    print(f"   {i}. Score: {score:.3f} | {desc}...")
            
            return {
                "success": True,
                "time": elapsed,
                "results_count": len(results),
                "sample_results": results[:3]
            }
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"\n❌ RAG Search Failed")
            print(f"   Error: {str(e)}")
            return {
                "success": False,
                "time": elapsed,
                "error": str(e)
            }
    
    async def test_individual_agents(self, query: str):
        """Test each agent individually"""
        print(f"\n{'='*70}")
        print(f"TEST 2: Individual Agent Performance")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        
        from backend.agents.base_agent import AgentContext
        
        context = AgentContext(query=query)
        agent_results = {}
        
        # Test Query Understanding Agent
        print(f"\n1. QueryUnderstandingAgent...")
        start = time.time()
        try:
            result = await self.orchestrator.query_agent.execute(context)
            elapsed = time.time() - start
            agent_results['query_understanding'] = {
                "success": result.success,
                "time": elapsed,
                "intent": result.output.get('intent', 'N/A'),
                "entities": result.output.get('entities', [])
            }
            print(f"   ✅ Completed in {elapsed:.3f}s")
            print(f"   Intent: {result.output.get('intent', 'N/A')}")
        except Exception as e:
            agent_results['query_understanding'] = {"success": False, "error": str(e)}
            print(f"   ❌ Failed: {e}")
        
        # Update context
        if agent_results.get('query_understanding', {}).get('success'):
            self.orchestrator._apply_result(context, result)
        
        # Test Data Retrieval Agent
        print(f"\n2. DataRetrievalAgent...")
        start = time.time()
        try:
            result = await self.orchestrator.retrieval_agent.execute(context)
            elapsed = time.time() - start
            agent_results['data_retrieval'] = {
                "success": result.success,
                "time": elapsed,
                "results_count": len(context.retrieved_data) if hasattr(context, 'retrieved_data') else 0
            }
            print(f"   ✅ Completed in {elapsed:.3f}s")
            print(f"   Retrieved: {agent_results['data_retrieval']['results_count']} inquiries")
        except Exception as e:
            agent_results['data_retrieval'] = {"success": False, "error": str(e)}
            print(f"   ❌ Failed: {e}")
        
        # Update context
        if agent_results.get('data_retrieval', {}).get('success'):
            self.orchestrator._apply_result(context, result)
        
        # Test Analytics Agent
        print(f"\n3. AnalyticsAgent...")
        start = time.time()
        try:
            result = await self.orchestrator.analytics_agent.execute(context)
            elapsed = time.time() - start
            analytics = result.output if result.success else {}
            agent_results['analytics'] = {
                "success": result.success,
                "time": elapsed,
                "has_temporal": 'temporal' in analytics,
                "has_geographic": 'geographic' in analytics,
                "has_confidence": 'confidence_score' in analytics,
                "category": analytics.get('category', 'N/A')
            }
            print(f"   ✅ Completed in {elapsed:.3f}s")
            print(f"   Temporal: {'✅' if agent_results['analytics']['has_temporal'] else '❌'}")
            print(f"   Geographic: {'✅' if agent_results['analytics']['has_geographic'] else '❌'}")
            print(f"   Category: {agent_results['analytics']['category']}")
        except Exception as e:
            agent_results['analytics'] = {"success": False, "error": str(e)}
            print(f"   ❌ Failed: {e}")
        
        # Update context
        if agent_results.get('analytics', {}).get('success'):
            self.orchestrator._apply_result(context, result)
        
        # Test Safety Signal Agent (if needed)
        if self.orchestrator._needs_safety_analysis(context):
            print(f"\n4. SafetySignalAgent...")
            start = time.time()
            try:
                result = await self.orchestrator.safety_agent.execute(context)
                elapsed = time.time() - start
                signals = context.safety_signals if hasattr(context, 'safety_signals') else []
                agent_results['safety_signal'] = {
                    "success": result.success,
                    "time": elapsed,
                    "signals_count": len(signals) if isinstance(signals, list) else 0
                }
                print(f"   ✅ Completed in {elapsed:.3f}s")
                print(f"   Signals: {agent_results['safety_signal']['signals_count']}")
            except Exception as e:
                agent_results['safety_signal'] = {"success": False, "error": str(e)}
                print(f"   ❌ Failed: {e}")
            
            # Update context
            if agent_results.get('safety_signal', {}).get('success'):
                self.orchestrator._apply_result(context, result)
        else:
            print(f"\n4. SafetySignalAgent... Skipped (not safety-related)")
            agent_results['safety_signal'] = {"skipped": True}
        
        # Test Insight Synthesis Agent
        print(f"\n5. InsightSynthesisAgent...")
        start = time.time()
        try:
            result = await self.orchestrator.synthesis_agent.execute(context)
            elapsed = time.time() - start
            insight = result.output if result.success else {}
            agent_results['insight_synthesis'] = {
                "success": result.success,
                "time": elapsed,
                "has_title": 'title' in insight,
                "has_category": 'category' in insight,
                "has_confidence": 'confidence_score' in insight,
                "has_impact": 'impact_assessment' in insight,
                "has_priority": 'priority' in insight,
                "has_evidence": 'evidence' in insight
            }
            print(f"   ✅ Completed in {elapsed:.3f}s")
            print(f"   Title: {'✅' if agent_results['insight_synthesis']['has_title'] else '❌'}")
            print(f"   Impact: {'✅' if agent_results['insight_synthesis']['has_impact'] else '❌'}")
            print(f"   Priority: {'✅' if agent_results['insight_synthesis']['has_priority'] else '❌'}")
        except Exception as e:
            agent_results['insight_synthesis'] = {"success": False, "error": str(e)}
            print(f"   ❌ Failed: {e}")
        
        return agent_results
    
    async def test_complete_workflow(self, query: str):
        """Test complete end-to-end workflow"""
        print(f"\n{'='*70}")
        print(f"TEST 3: Complete Workflow Performance")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        
        start_time = time.time()
        
        try:
            result = await self.orchestrator.process_query(query)
            total_time = time.time() - start_time
            
            print(f"\n✅ Complete Workflow Completed")
            print(f"   Total Time: {total_time:.3f}s")
            
            # Check execution log
            execution_log = result.get('execution_log', [])
            print(f"\n   Execution Steps:")
            for step in execution_log:
                agent = step.get('agent', 'Unknown')
                status = step.get('status', 'unknown')
                step_time = step.get('time', 'N/A')
                print(f"   {step.get('step', '?')}. {agent:30} → {status:8} ({step_time})")
            
            # Verify all components
            components = {
                'Title': 'title' in result and result['title'],
                'Category': 'category' in result and result['category'],
                'Confidence': 'confidence_score' in result,
                'Summary': 'summary' in result,
                'Key Findings': 'key_findings' in result,
                'Recommended Actions': 'recommended_actions' in result,
                'Evidence': 'evidence' in result,
                'Impact Assessment': 'impact_assessment' in result,
                'Priority': 'priority' in result,
                'Execution Log': 'execution_log' in result
            }
            
            print(f"\n   Component Verification:")
            for name, present in components.items():
                status = '✅' if present else '❌'
                print(f"   {status} {name}")
            
            # Show sample output
            print(f"\n   Sample Output:")
            print(f"   Title: {result.get('title', 'N/A')[:60]}...")
            print(f"   Category: {result.get('category', 'N/A')}")
            print(f"   Confidence: {result.get('confidence', result.get('confidence_score', 'N/A'))}")
            if result.get('priority'):
                print(f"   Priority: {result['priority'].get('priority_level', 'N/A')}")
            if result.get('impact_assessment'):
                print(f"   Impact: {result['impact_assessment'].get('overall_impact_level', 'N/A')}")
            
            return {
                "success": True,
                "total_time": total_time,
                "components": components,
                "result": result
            }
        except Exception as e:
            total_time = time.time() - start_time
            print(f"\n❌ Complete Workflow Failed")
            print(f"   Error: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "total_time": total_time,
                "error": str(e)
            }
    
    async def run_all_tests(self):
        """Run all performance tests"""
        print(f"\n{'='*70}")
        print(f"COMPREHENSIVE PERFORMANCE TEST")
        print(f"{'='*70}")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        test_queries = [
            "What should we worry about right now?",
            "Show me emerging side effect patterns for Tramadol in Germany",
            "fatigue reports in Germany"
        ]
        
        all_results = {}
        
        # Test 1: RAG Search
        print(f"\n{'='*70}")
        print(f"PHASE 1: RAG Search Tests")
        print(f"{'='*70}")
        rag_results = []
        for query in test_queries[:2]:  # Test first 2 queries
            result = await self.test_rag_search(query)
            rag_results.append(result)
        all_results['rag_search'] = rag_results
        
        # Test 2: Individual Agents
        print(f"\n{'='*70}")
        print(f"PHASE 2: Individual Agent Tests")
        print(f"{'='*70}")
        agent_results = await self.test_individual_agents(test_queries[0])
        all_results['individual_agents'] = agent_results
        
        # Test 3: Complete Workflow
        print(f"\n{'='*70}")
        print(f"PHASE 3: Complete Workflow Tests")
        print(f"{'='*70}")
        workflow_results = []
        for query in test_queries:
            result = await self.test_complete_workflow(query)
            workflow_results.append(result)
        all_results['complete_workflow'] = workflow_results
        
        # Summary
        print(f"\n{'='*70}")
        print(f"PERFORMANCE SUMMARY")
        print(f"{'='*70}")
        
        # RAG Search Summary
        rag_success = sum(1 for r in rag_results if r.get('success'))
        print(f"\nRAG Search:")
        print(f"   Success Rate: {rag_success}/{len(rag_results)} ({rag_success/len(rag_results)*100:.1f}%)")
        if rag_results:
            avg_time = sum(r.get('time', 0) for r in rag_results) / len(rag_results)
            print(f"   Average Time: {avg_time:.3f}s")
        
        # Individual Agents Summary
        print(f"\nIndividual Agents:")
        agent_success = sum(1 for k, v in agent_results.items() if v.get('success'))
        print(f"   Success Rate: {agent_success}/{len(agent_results)} ({agent_success/len(agent_results)*100:.1f}%)")
        total_agent_time = sum(v.get('time', 0) for v in agent_results.values() if 'time' in v)
        print(f"   Total Time: {total_agent_time:.3f}s")
        
        # Complete Workflow Summary
        workflow_success = sum(1 for r in workflow_results if r.get('success'))
        print(f"\nComplete Workflow:")
        print(f"   Success Rate: {workflow_success}/{len(workflow_results)} ({workflow_success/len(workflow_results)*100:.1f}%)")
        if workflow_results:
            avg_time = sum(r.get('total_time', 0) for r in workflow_results) / len(workflow_results)
            print(f"   Average Time: {avg_time:.3f}s")
        
        print(f"\n{'='*70}")
        print(f"Test Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}")
        
        return all_results

async def main():
    tester = PerformanceTester()
    results = await tester.run_all_tests()
    return results

if __name__ == "__main__":
    results = asyncio.run(main())

