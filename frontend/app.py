"""
Streamlit frontend - Enhanced Chat Interface with NL features
Implements Natural Language Chatbot Interface features
"""
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime

# Page config
st.set_page_config(
    page_title="Medical AI Platform",
    page_icon="🏥",
    layout="wide"
)

# API base URL
API_BASE = "http://localhost:8000/api/v1"

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "insights" not in st.session_state:
    st.session_state.insights = []
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "quick_actions" not in st.session_state:
    st.session_state.quick_actions = []

st.title("🏥 Medical AI Platform")
st.sidebar.title("Navigation")

# User role selection for personalized suggestions
user_role = st.sidebar.selectbox(
    "Your Role",
    ["General", "Medical Affairs", "Product Management", "Executive"],
    help="Select your role for personalized suggestions"
)

# Navigation
page = st.sidebar.selectbox("Choose a page", [
    "Dashboard",
    "Upload Data",
    "Search",
    "Chat",
    "Insights"
])

if page == "Dashboard":
    st.header("Dashboard")
    st.info("Upload data and start searching to see insights here")
    
    # Quick stats
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Inquiries", "0")
    with col2:
        st.metric("Active Insights", len(st.session_state.insights))
    with col3:
        st.metric("Search Queries", len(st.session_state.messages))

elif page == "Upload Data":
    st.header("Upload Medical Inquiry Data")
    
    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=['csv', 'xlsx', 'xls'],
        help="Upload a file with columns: Description, Trade Name, Country, Case Created On, Reporter Type"
    )
    
    if uploaded_file is not None:
        if st.button("Upload and Process"):
            with st.spinner("Processing file..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    response = requests.post(f"{API_BASE}/upload", files=files)
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.success(f"✅ Successfully processed {result['records_processed']} records!")
                        st.info(f"PII redactions: {result['pii_redactions']}")
                    else:
                        st.error(f"Upload failed: {response.text}")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

elif page == "Search":
    st.header("Search Inquiries")
    
    query = st.text_input("Enter your search query", placeholder="e.g., fatigue reports for Product X")
    
    col1, col2 = st.columns(2)
    with col1:
        trade_name = st.text_input("Filter by Trade Name (optional)", "")
    with col2:
        country = st.text_input("Filter by Country (optional)", "")
    
    if st.button("Search"):
        if query:
            with st.spinner("Searching..."):
                try:
                    filters = {}
                    if trade_name:
                        filters['trade_name'] = trade_name
                    if country:
                        filters['country'] = country
                    
                    response = requests.post(
                        f"{API_BASE}/search",
                        json={"query": query, "filters": filters, "top_k": 20}
                    )
                    
                    if response.status_code == 200:
                        results = response.json()
                        st.success(f"Found {results['total']} results")
                        
                        for i, result in enumerate(results['results'][:10], 1):
                            with st.expander(f"Result {i}: {result['metadata'].get('trade_name', 'N/A')} - {result['metadata'].get('country', 'N/A')}"):
                                st.write("**Description:**", result['description'][:500])
                                st.write("**Metadata:**", result['metadata'])
                                if result.get('distance'):
                                    st.write(f"**Relevance Score:** {1 - result['distance']:.3f}")
                    else:
                        st.error(f"Search failed: {response.text}")
                except Exception as e:
                    st.error(f"Error: {str(e)}")
        else:
            st.warning("Please enter a search query")

elif page == "Chat":
    st.header("💬 AI Chat Assistant")
    
    # Load proactive suggestions and quick actions
    if not st.session_state.quick_actions:
        try:
            role_map = {
                "Medical Affairs": "medical_affairs",
                "Product Management": "product_management",
                "Executive": "executive"
            }
            role_param = role_map.get(user_role, None)
            
            suggestions_response = requests.get(
                f"{API_BASE}/chat/suggestions",
                params={"session_id": st.session_state.session_id, "user_role": role_param}
            )
            
            if suggestions_response.status_code == 200:
                suggestions_data = suggestions_response.json()
                st.session_state.quick_actions = suggestions_data.get("quick_actions", [])
                st.session_state.proactive_suggestions = suggestions_data.get("suggestions", [])
        except:
            pass
    
    # Display proactive suggestions (enhanced with context-based suggestions)
    if st.session_state.get("proactive_suggestions"):
        with st.expander("💡 Proactive Suggestions", expanded=True):
            for suggestion in st.session_state.proactive_suggestions[:5]:
                priority_emoji = "🔴" if suggestion.get("priority") == "high" else "🟡" if suggestion.get("priority") == "medium" else "🟢"
                icon = suggestion.get("icon", "💡")
                suggestion_type = suggestion.get("type", "")
                
                # Display based on type
                if suggestion_type == "weekly_digest":
                    st.write(f"{icon} **{suggestion.get('title')}**")
                    st.caption(suggestion.get('description'))
                    # Show insights if available
                    if suggestion.get("insights"):
                        for insight_item in suggestion.get("insights", []):
                            category = insight_item.get("category", "")
                            title = insight_item.get("title", "")
                            confidence = insight_item.get("confidence")
                            impact = insight_item.get("impact")
                            trend = insight_item.get("trend")
                            
                            if confidence:
                                st.write(f"  - **{category}**: {title} (Confidence: {confidence:.2f})")
                            elif impact:
                                st.write(f"  - **{category}**: {title} (Impact: {impact})")
                            elif trend:
                                st.write(f"  - **{category}**: {title} (Trend: {trend})")
                            else:
                                st.write(f"  - **{category}**: {title}")
                    
                    # Add button to explore
                    if suggestion.get("query"):
                        if st.button(f"Explore: {suggestion.get('query')}", key=f"proactive_{suggestion.get('type')}"):
                            st.session_state.quick_query = suggestion.get("query")
                            st.rerun()
                
                elif suggestion_type == "context_based":
                    st.write(f"{icon} **{suggestion.get('title')}**")
                    if suggestion.get("context"):
                        st.caption(f"{suggestion.get('context')}: {suggestion.get('description')}")
                    else:
                        st.caption(suggestion.get('description'))
                    if suggestion.get("query"):
                        if st.button(f"Explore", key=f"proactive_{suggestion.get('type')}_{suggestion.get('title')}"):
                            st.session_state.quick_query = suggestion.get("query")
                            st.rerun()
                
                elif suggestion_type == "role_based":
                    role = suggestion.get("role", "")
                    st.write(f"{icon} **FOR {role.upper()}**: {suggestion.get('title')}")
                    st.caption(suggestion.get('description'))
                    if suggestion.get("sla"):
                        st.caption(f"⏰ SLA: {suggestion.get('sla')}")
                    if suggestion.get("query"):
                        if st.button(f"Review", key=f"proactive_{suggestion.get('type')}_{suggestion.get('title')}"):
                            st.session_state.quick_query = suggestion.get("query")
                            st.rerun()
                
                else:
                    st.write(f"{priority_emoji} {icon} **{suggestion.get('title')}**")
                    st.caption(suggestion.get('description'))
                    if suggestion.get("query"):
                        if st.button(f"Explore", key=f"proactive_{suggestion.get('type')}_{suggestion.get('title')}"):
                            st.session_state.quick_query = suggestion.get("query")
                            st.rerun()
                
                st.divider()
    
    # Quick Action Buttons (Enhanced Display)
    if st.session_state.quick_actions:
        st.subheader("⚡ Quick Actions")
        st.caption("One-click access to frequently used analytical queries")
        
        # Display all categories
        for category in st.session_state.quick_actions:
            category_icon = category.get("icon", "📌")
            category_name = category.get("category", "")
            category_desc = category.get("description", "")
            
            with st.expander(f"{category_icon} {category_name}", expanded=(category_name == "Recommended Actions")):
                if category_desc:
                    st.caption(category_desc)
                
                # Display actions in a grid
                actions = category.get("actions", [])
                if actions:
                    # Use columns for better layout (3 columns)
                    cols = st.columns(min(3, len(actions)))
                    for i, action in enumerate(actions):
                        with cols[i % 3]:
                            action_icon = action.get("icon", "📌")
                            action_label = action.get("label", "")
                            action_query = action.get("query", "")
                            action_reason = action.get("reason", "")
                            
                            # Create button with icon and label
                            button_text = f"{action_icon} {action_label}"
                            if st.button(button_text, key=f"quick_{category_name}_{i}", use_container_width=True):
                                st.session_state.quick_query = action_query
                                st.rerun()
                            
                            # Show reason if available (for recommended actions)
                            if action_reason:
                                st.caption(f"💡 {action_reason}")
                
                st.divider()
        
        # Add Custom Action button (placeholder for future customization feature)
        if st.button("➕ Add Custom Action", key="add_custom_action"):
            st.info("Custom action feature coming soon! You'll be able to save your frequently used queries.")
    
    # Handle quick query
    if st.session_state.get("quick_query"):
        prompt = st.session_state.quick_query
        del st.session_state.quick_query
    else:
        prompt = None
    
    # Display chat history with context
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
            
            # Show insight details if available
            if "insight" in message:
                insight = message["insight"]
                
                # Source Citations with Evidence Display
                if insight.get("evidence"):
                    evidence = insight["evidence"]
                    
                    # Display evidence section
                    st.write("**📚 EVIDENCE:**")
                    
                    # Show citation summary
                    citations = evidence.get("citations", [])
                    if citations:
                        citation_text = []
                        for i, citation in enumerate(citations, 1):
                            superscript_map = {1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵"}
                            marker = superscript_map.get(i, str(i))
                            citation_text.append(f"{marker} {citation.get('label', '')}")
                        
                        st.write(" ".join(citation_text))
                    
                    # Detailed evidence with hover previews
                    evidence_display = evidence.get("evidence_display", {})
                    citation_summary = evidence_display.get("citation_summary", [])
                    
                    if citation_summary:
                        with st.expander("📋 View Detailed Evidence", expanded=False):
                            for citation_item in citation_summary:
                                st.write(f"**{citation_item.get('marker', '')} {citation_item.get('label', '')}**")
                                
                                cases = citation_item.get("cases", [])
                                for case in cases[:5]:  # Show top 5 per category
                                    with st.container():
                                        col1, col2 = st.columns([4, 1])
                                        with col1:
                                            st.write(f"**Case {case.get('case_id', 'N/A')}:** {case.get('excerpt', '')[:150]}...")
                                            # Show metadata if available
                                            metadata = case.get("metadata", {})
                                            if metadata:
                                                meta_parts = []
                                                if metadata.get("country"):
                                                    meta_parts.append(f"Country: {metadata['country']}")
                                                if metadata.get("trade_name"):
                                                    meta_parts.append(f"Product: {metadata['trade_name']}")
                                                if metadata.get("reporter_type"):
                                                    meta_parts.append(f"Reporter: {metadata['reporter_type']}")
                                                if meta_parts:
                                                    st.caption(" | ".join(meta_parts))
                                        with col2:
                                            st.caption(f"Relevance: {case.get('relevance_score', 0):.2f}")
                                    
                                    # Hover preview (using expander for full case details)
                                    with st.expander(f"🔍 View Full Case {case.get('case_id', 'N/A')}", expanded=False):
                                        st.write(f"**Full Description:**")
                                        st.write(case.get("full_description", case.get("excerpt", "")))
                                        st.write(f"**Relevance Score:** {case.get('relevance_score', 0):.2f}")
                                        if case.get("metadata"):
                                            st.write(f"**Metadata:** {case.get('metadata')}")
                    
                    # Fallback to old format if new format not available
                    elif evidence.get("supporting_cases"):
                        with st.expander("📚 View Source Evidence", expanded=False):
                            st.write(f"**Total Cases:** {evidence.get('total_supporting_cases', 0)}")
                            
                            for i, case in enumerate(evidence.get("supporting_cases", [])[:5], 1):
                                st.write(f"**Case {i}:** {case.get('description_excerpt', '')[:200]}...")
                                st.caption(f"Relevance: {case.get('relevance_score', 0):.2f}")
                
                # Explain Why
                if insight.get("reasoning_chain"):
                    with st.expander("🔍 Explain Why"):
                        reasoning = insight["reasoning_chain"]
                        for step in reasoning:
                            st.write(f"**Step {step.get('step')}:** {step.get('agent')}")
                            st.caption(step.get('action'))
                
                # Chart visualization
                if insight.get("chart_type"):
                    chart_type = insight["chart_type"]
                    st.caption(f"📊 Suggested Chart Type: {chart_type}")
            
            # Follow-up suggestions (text format)
            if "follow_ups" in message:
                st.write("**💡 Suggested Follow-ups:**")
                for follow_up in message["follow_ups"][:3]:
                    if st.button(follow_up, key=f"followup_{hash(follow_up)}"):
                        st.session_state.quick_query = follow_up
                        st.rerun()
            
            # Follow-up options (structured buttons with icons)
            if "follow_up_options" in message:
                st.write("**⚡ Quick Actions:**")
                options = message["follow_up_options"]
                # Display in columns for better layout
                cols = st.columns(min(3, len(options)))
                for idx, option in enumerate(options[:6]):
                    with cols[idx % len(cols)]:
                        icon = option.get("icon", "📌")
                        label = option.get("label", "")
                        query = option.get("query", "")
                        if st.button(f"{icon} {label}", key=f"option_{hash(query)}"):
                            st.session_state.quick_query = query
                            st.rerun()
            
    # Chat input
    if prompt := (prompt or st.chat_input("Ask a question about medical inquiries...")):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)
        
        # Get AI response with conversation context
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = requests.post(
                        f"{API_BASE}/chat/query",
                        json={
                            "query": prompt,
                            "session_id": st.session_state.session_id,
                            "user_role": user_role if user_role != "General" else None
                        }
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        
                        # Store session ID
                        if result.get("session_id"):
                            st.session_state.session_id = result["session_id"]
                        
                        # Check if clarification is needed
                        if result.get("needs_clarification"):
                            clarification = result.get("clarification", {})
                            st.write(f"**{clarification.get('message', 'I need more information:')}**")
                            
                            # Display clarification options as buttons
                            options = clarification.get("options", [])
                            for option in options:
                                col1, col2 = st.columns([3, 1])
                                with col1:
                                    st.write(f"• {option.get('label', '')}")
                                with col2:
                                    if st.button("Select", key=f"clarify_{hash(option.get('query', ''))}"):
                                        # Use the query from the option
                                        st.session_state.quick_query = option.get("query", "")
                                        st.rerun()
                            
                            # Store clarification message
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": clarification.get("message", ""),
                                "clarification": True,
                                "options": options
                            })
                        else:
                            # Normal insight response
                            insight = result.get("insight", {})
                            
                            # Display insight
                            st.write(f"**{insight.get('title', 'Analysis Result')}**")
                            st.write(insight.get('summary', ''))
                            
                            # Key metrics
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Category", insight.get('category', 'N/A'))
                            with col2:
                                st.metric("Confidence", f"{insight.get('confidence_score', 0):.0%}")
                            with col3:
                                if insight.get("priority"):
                                    st.metric("Priority", insight["priority"].get("priority_level", "N/A"))
                            
                            # Key Findings
                            if insight.get('key_findings'):
                                st.write("**Key Findings:**")
                                for finding in insight['key_findings']:
                                    st.write(f"- {finding}")
                            
                            # Source Citations with Evidence Display
                            if insight.get("evidence"):
                                evidence = insight["evidence"]
                                
                                # Display evidence section
                                st.write("**📚 EVIDENCE:**")
                                
                                # Show citation summary
                                citations = evidence.get("citations", [])
                                if citations:
                                    citation_text = []
                                    for i, citation in enumerate(citations, 1):
                                        superscript_map = {1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵"}
                                        marker = superscript_map.get(i, str(i))
                                        citation_text.append(f"{marker} {citation.get('label', '')}")
                                    
                                    st.write(" ".join(citation_text))
                                
                                # Detailed evidence with hover previews
                                evidence_display = evidence.get("evidence_display", {})
                                citation_summary = evidence_display.get("citation_summary", [])
                                
                                if citation_summary:
                                    with st.expander("📋 View Detailed Evidence", expanded=False):
                                        for citation_item in citation_summary:
                                            st.write(f"**{citation_item.get('marker', '')} {citation_item.get('label', '')}**")
                                            
                                            cases = citation_item.get("cases", [])
                                            for case in cases[:5]:  # Show top 5 per category
                                                with st.container():
                                                    col1, col2 = st.columns([4, 1])
                                                    with col1:
                                                        st.write(f"**Case {case.get('case_id', 'N/A')}:** {case.get('excerpt', '')[:150]}...")
                                                        # Show metadata if available
                                                        metadata = case.get("metadata", {})
                                                        if metadata:
                                                            meta_parts = []
                                                            if metadata.get("country"):
                                                                meta_parts.append(f"Country: {metadata['country']}")
                                                            if metadata.get("trade_name"):
                                                                meta_parts.append(f"Product: {metadata['trade_name']}")
                                                            if metadata.get("reporter_type"):
                                                                meta_parts.append(f"Reporter: {metadata['reporter_type']}")
                                                            if meta_parts:
                                                                st.caption(" | ".join(meta_parts))
                                                    with col2:
                                                        st.caption(f"Relevance: {case.get('relevance_score', 0):.2f}")
                                                
                                                # Hover preview (using tooltip/expander)
                                                with st.expander(f"🔍 View Full Case {case.get('case_id', 'N/A')}", expanded=False):
                                                    st.write(f"**Full Description:**")
                                                    st.write(case.get("full_description", case.get("excerpt", "")))
                                                    st.write(f"**Relevance Score:** {case.get('relevance_score', 0):.2f}")
                                                    if case.get("metadata"):
                                                        st.write(f"**Metadata:** {case.get('metadata')}")
                                
                                # Fallback to old format if new format not available
                                elif evidence.get("supporting_cases"):
                                    with st.expander("📚 View Source Evidence", expanded=False):
                                        st.write(f"**Total Cases:** {evidence.get('total_supporting_cases', 0)}")
                                        
                                        for i, case in enumerate(evidence.get("supporting_cases", [])[:5], 1):
                                            st.write(f"**Case {i}:** {case.get('description_excerpt', '')[:200]}...")
                                            st.caption(f"Relevance: {case.get('relevance_score', 0):.2f}")
                            
                            # Explain Why - Comprehensive Explanation
                            explanation = result.get("explanation", {}) or insight.get("explanation", {})
                            if explanation or insight.get("reasoning_chain"):
                                with st.expander("🔍 Explain Why", expanded=False):
                                    st.write("**EXPLANATION: Why this insight was generated**")
                                    st.write("─" * 60)
                                    
                                    # Reasoning Chain
                                    reasoning_chain = explanation.get("reasoning_chain", insight.get("reasoning_chain", []))
                                    if reasoning_chain:
                                        st.write("**REASONING CHAIN:**")
                                        for i, step in enumerate(reasoning_chain, 1):
                                            if isinstance(step, dict):
                                                category = step.get("category", "")
                                                description = step.get("description", step.get("action", ""))
                                                agent = step.get("agent", "")
                                                
                                                if category:
                                                    st.write(f"{i}. **{category}**: {description}")
                                                else:
                                                    status_emoji = "✅" if step.get("status") == "success" else "⚠️"
                                                    st.write(f"{status_emoji} {i}. **{agent}**: {description}")
                                                
                                                # Show details if available
                                                if step.get("details"):
                                                    details = step["details"]
                                                    detail_parts = []
                                                    for key, value in details.items():
                                                        detail_parts.append(f"{key}: {value}")
                                                    if detail_parts:
                                                        st.caption(" | ".join(detail_parts))
                                            else:
                                                st.write(f"{i}. {step}")
                                    
                                    # Confidence Decomposition
                                    confidence_decomp = explanation.get("confidence_decomposition", {})
                                    if confidence_decomp:
                                        st.write("")
                                        st.write("**CONFIDENCE DECOMPOSITION:**")
                                        
                                        factors = [
                                            ("pattern_strength", "Pattern strength"),
                                            ("statistical_significance", "Statistical significance"),
                                            ("clinical_relevance", "Clinical relevance"),
                                            ("novelty", "Novelty"),
                                            ("evidence_quality", "Evidence quality")
                                        ]
                                        
                                        for factor_key, factor_label in factors:
                                            if factor_key in confidence_decomp:
                                                factor_data = confidence_decomp[factor_key]
                                                score = factor_data.get("score", 0.0)
                                                max_score = factor_data.get("max", 1.0)
                                                explanation_text = factor_data.get("explanation", "")
                                                st.write(f"- **{factor_label}**: {score:.2f}/{max_score:.1f} ({explanation_text})")
                                        
                                        overall = confidence_decomp.get("overall", 0.0)
                                        st.write(f"- **OVERALL**: {overall:.2f}/1.0")
                                    
                                    # Alternative Explanations
                                    alternatives = explanation.get("alternative_explanations", [])
                                    if alternatives:
                                        st.write("")
                                        st.write("**ALTERNATIVE EXPLANATIONS CONSIDERED:**")
                                        for alt in alternatives:
                                            explanation_text = alt.get("explanation", "")
                                            assessment = alt.get("assessment", "")
                                            confidence = alt.get("confidence", "")
                                            st.write(f"- **{explanation_text}**: {assessment} (Confidence: {confidence})")
                                    
                                    # What Would Change
                                    what_would_change = explanation.get("what_would_change", [])
                                    if what_would_change:
                                        st.write("")
                                        st.write("**WHAT WOULD CHANGE THIS ASSESSMENT?**")
                                        for change in what_would_change:
                                            st.write(f"- {change}")
                                    
                                    # Fallback: Simple reasoning chain if no comprehensive explanation
                                    if not explanation and insight.get("reasoning_chain"):
                                        st.write("**REASONING CHAIN:**")
                                        for step in insight["reasoning_chain"]:
                                            st.write(f"**Step {step.get('step')}:** {step.get('agent')}")
                                            st.caption(step.get('action'))
                            
                            # Chart Type
                            if result.get("chart_type"):
                                chart_type = result["chart_type"]
                                st.info(f"📊 Suggested visualization: {chart_type.upper()} chart")
                            
                            # Follow-up Suggestions (text format)
                            if result.get("follow_up_suggestions"):
                                st.write("**💡 Suggested Follow-ups:**")
                                follow_up_cols = st.columns(min(3, len(result["follow_up_suggestions"])))
                                for i, follow_up in enumerate(result["follow_up_suggestions"][:6]):
                                    with follow_up_cols[i % 3]:
                                        if st.button(follow_up, key=f"followup_{i}", use_container_width=True):
                                            st.session_state.quick_query = follow_up
                                            st.rerun()
                            
                            # Quick Action Buttons (in chat response)
                            if result.get("follow_up_options"):
                                st.write("**⚡ QUICK ACTIONS:**")
                                options = result["follow_up_options"]
                                option_cols = st.columns(min(3, len(options)))
                                for i, option in enumerate(options[:6]):
                                    with option_cols[i % 3]:
                                        icon = option.get("icon", "📌")
                                        label = option.get("label", "")
                                        query = option.get("query", "")
                                        if st.button(f"{icon} {label}", key=f"option_{i}", use_container_width=True):
                                            st.session_state.quick_query = query
                                            st.rerun()
                            
                            # Store message with all data
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": f"{insight.get('title', '')}\n\n{insight.get('summary', '')}",
                                "insight": insight,
                                "follow_ups": result.get("follow_up_suggestions", []),
                                "follow_up_options": result.get("follow_up_options", []),
                                "proactive_suggestions": result.get("proactive_suggestions", []),  # Context-based suggestions
                                "reasoning_chain": result.get("reasoning_chain", []),
                                "explanation": result.get("explanation", {}),  # Comprehensive explanation
                                "chart_type": result.get("chart_type")
                            })
                            if insight:
                                st.session_state.insights.append(insight)
                            
                            # Display proactive suggestions from chat response
                            if result.get("proactive_suggestions"):
                                with st.expander("💡 Context-Based Suggestions", expanded=False):
                                    for suggestion in result.get("proactive_suggestions", [])[:3]:
                                        icon = suggestion.get("icon", "💡")
                                        st.write(f"{icon} **{suggestion.get('title')}**")
                                        st.caption(suggestion.get('description'))
                                        if suggestion.get("query"):
                                            if st.button(f"Explore", key=f"context_{suggestion.get('title')}"):
                                                st.session_state.quick_query = suggestion.get("query")
                                                st.rerun()
                    else:
                        error_msg = f"Error: {response.text}"
                        st.error(error_msg)
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": error_msg
                        })
                except Exception as e:
                    error_msg = f"Error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })

elif page == "Insights":
    st.header("Generated Insights")
    
    if st.session_state.insights:
        for i, insight in enumerate(st.session_state.insights, 1):
            with st.container():
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.subheader(f"{i}. {insight['title']}")
                    st.write(insight['summary'])
                with col2:
                    st.metric("Confidence", f"{insight['confidence_score']:.0%}")
                    st.write(f"**Category:** {insight['category']}")
                    st.write(f"**Status:** {insight['status']}")
                
                if insight.get('key_findings'):
                    with st.expander("Key Findings"):
                        for finding in insight['key_findings']:
                            st.write(f"- {finding}")
                
                st.divider()
    else:
        st.info("No insights generated yet. Use the Chat page to generate insights.")

# Sidebar info
st.sidebar.markdown("---")
st.sidebar.info("""
**Quick Start:**
1. Upload data (CSV/Excel)
2. Search inquiries
3. Chat with AI to generate insights
4. Review insights
""")
