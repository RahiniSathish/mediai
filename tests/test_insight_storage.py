"""
Comprehensive test for Insight Storage, Retrieval, and Listing
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uuid
from datetime import datetime
from backend.services.insight_storage import (
    initialize_insights_table,
    save_insight,
    get_insight_by_id,
    list_insights,
    update_insight_status,
    delete_insight
)

def test_insight_storage():
    """Test all insight storage functionality"""
    print("=" * 70)
    print("TESTING INSIGHT STORAGE, RETRIEVAL, AND LISTING")
    print("=" * 70)
    
    results = {
        "table_initialization": False,
        "save_insight": False,
        "get_insight_by_id": False,
        "list_insights": False,
        "update_status": False,
        "delete_insight": False,
        "filtering": False,
        "pagination": False
    }
    
    # Test 1: Initialize table
    print("\n1️⃣  Testing Table Initialization...")
    success, error = initialize_insights_table()
    if success:
        print("   ✅ Table initialization: SUCCESS")
        results["table_initialization"] = True
    else:
        print(f"   ❌ Table initialization: FAILED - {error}")
        if "connection" in error.lower() or "database" in error.lower():
            print("   ⚠️  Database not available - this is expected if DATABASE_URL is not set")
            print("   ⚠️  All tests will be skipped")
            return results
    
    # Test 2: Save insight
    print("\n2️⃣  Testing Save Insight...")
    test_insight = {
        "id": str(uuid.uuid4()),
        "title": "Test Insight - Side Effects Analysis",
        "category": "Safety",
        "category_details": {
            "primary": "Safety",
            "secondary": "Operational",
            "tertiary": "Commercial"
        },
        "confidence_score": 0.85,
        "confidence": "High (0.85) - analytics, safety signals, multiple agent validation",
        "summary": "Analysis reveals increased reports of dizziness and nausea in Product X",
        "key_findings": [
            "30% increase in dizziness reports",
            "15% increase in nausea reports",
            "Geographic concentration in Germany"
        ],
        "recommended_actions": [
            "Review Product X formulation",
            "Investigate German market specifically",
            "Consider patient education materials"
        ],
        "evidence": {
            "supporting_cases": 45,
            "evidence_quality": 0.9
        },
        "impact_assessment": {
            "safety_impact": "High",
            "commercial_impact": "Medium",
            "overall_impact_score": 7.5
        },
        "priority": {
            "priority_level": "High",
            "priority_score": 8.2
        },
        "status": "pending_review",
        "agents_involved": ["Analytics", "SafetySignal", "InsightSynthesis"],
        "supporting_cases": ["case1", "case2", "case3"],
        "evidence_summary": "45 supporting cases found",
        "created_at": datetime.now().isoformat(),
        "query": "What are the side effects of Product X?"
    }
    
    success, error = save_insight(test_insight)
    if success:
        print(f"   ✅ Save insight: SUCCESS (ID: {test_insight['id']})")
        results["save_insight"] = True
        insight_id = test_insight['id']
    else:
        print(f"   ❌ Save insight: FAILED - {error}")
        return results
    
    # Test 3: Get insight by ID
    print("\n3️⃣  Testing Get Insight by ID...")
    retrieved = get_insight_by_id(insight_id)
    if retrieved:
        print(f"   ✅ Get insight by ID: SUCCESS")
        print(f"      Title: {retrieved.get('title')}")
        print(f"      Category: {retrieved.get('category')}")
        print(f"      Confidence: {retrieved.get('confidence_score')}")
        print(f"      Status: {retrieved.get('status')}")
        
        # Verify fields
        if retrieved.get('id') == insight_id:
            results["get_insight_by_id"] = True
        else:
            print(f"   ⚠️  ID mismatch: expected {insight_id}, got {retrieved.get('id')}")
    else:
        print(f"   ❌ Get insight by ID: FAILED - Insight not found")
    
    # Test 4: List insights (basic)
    print("\n4️⃣  Testing List Insights (Basic)...")
    list_result = list_insights(limit=10)
    if list_result.get("insights") is not None:
        total = list_result.get("total", 0)
        insights = list_result.get("insights", [])
        print(f"   ✅ List insights: SUCCESS")
        print(f"      Total insights: {total}")
        print(f"      Returned: {len(insights)}")
        if insights:
            print(f"      First insight: {insights[0].get('title', 'N/A')}")
        results["list_insights"] = True
    else:
        error = list_result.get("error", "Unknown error")
        print(f"   ❌ List insights: FAILED - {error}")
    
    # Test 5: Filtering
    print("\n5️⃣  Testing Filtering...")
    filtered_result = list_insights(category="Safety", limit=10)
    if filtered_result.get("insights") is not None:
        filtered_count = len(filtered_result.get("insights", []))
        print(f"   ✅ Filter by category: SUCCESS")
        print(f"      Found {filtered_count} Safety insights")
        results["filtering"] = True
    else:
        print(f"   ❌ Filter by category: FAILED")
    
    # Test filtering by confidence
    high_confidence_result = list_insights(min_confidence=0.8, limit=10)
    if high_confidence_result.get("insights") is not None:
        high_conf_count = len(high_confidence_result.get("insights", []))
        print(f"   ✅ Filter by confidence: SUCCESS")
        print(f"      Found {high_conf_count} insights with confidence >= 0.8")
    else:
        print(f"   ❌ Filter by confidence: FAILED")
    
    # Test filtering by status
    status_result = list_insights(status="pending_review", limit=10)
    if status_result.get("insights") is not None:
        status_count = len(status_result.get("insights", []))
        print(f"   ✅ Filter by status: SUCCESS")
        print(f"      Found {status_count} insights with status 'pending_review'")
    else:
        print(f"   ❌ Filter by status: FAILED")
    
    # Test 6: Pagination
    print("\n6️⃣  Testing Pagination...")
    page1 = list_insights(limit=5, offset=0)
    page2 = list_insights(limit=5, offset=5)
    if page1.get("insights") is not None and page2.get("insights") is not None:
        print(f"   ✅ Pagination: SUCCESS")
        print(f"      Page 1: {len(page1.get('insights', []))} insights")
        print(f"      Page 2: {len(page2.get('insights', []))} insights")
        print(f"      Has more (page 1): {page1.get('has_more', False)}")
        results["pagination"] = True
    else:
        print(f"   ❌ Pagination: FAILED")
    
    # Test 7: Update status
    print("\n7️⃣  Testing Update Status...")
    success, error = update_insight_status(insight_id, "approved")
    if success:
        updated = get_insight_by_id(insight_id)
        if updated and updated.get("status") == "approved":
            print(f"   ✅ Update status: SUCCESS")
            print(f"      Status changed to: {updated.get('status')}")
            results["update_status"] = True
        else:
            print(f"   ⚠️  Update status: Status not updated correctly")
    else:
        print(f"   ❌ Update status: FAILED - {error}")
    
    # Test 8: Delete insight
    print("\n8️⃣  Testing Delete Insight...")
    success, error = delete_insight(insight_id)
    if success:
        deleted_check = get_insight_by_id(insight_id)
        if deleted_check is None:
            print(f"   ✅ Delete insight: SUCCESS")
            print(f"      Insight {insight_id} deleted")
            results["delete_insight"] = True
        else:
            print(f"   ⚠️  Delete insight: Insight still exists")
    else:
        print(f"   ❌ Delete insight: FAILED - {error}")
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    
    total_tests = len(results)
    passed_tests = sum(1 for v in results.values() if v)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {test_name.replace('_', ' ').title()}: {status}")
    
    print(f"\nTotal: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED! Insight storage, retrieval, and listing are working correctly!")
    else:
        print(f"\n⚠️  {total_tests - passed_tests} test(s) failed. Check errors above.")
    
    return results

if __name__ == "__main__":
    test_insight_storage()

