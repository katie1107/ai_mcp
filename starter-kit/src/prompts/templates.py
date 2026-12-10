"""TODO (Episode 13): Implement prompt templates."""
from __future__ import annotations

def register(mcp):
    # TODO: Register incident_report(issue, affected_system) prompt
    @mcp.prompt("")
    async def  incident_report(issue: str, affected_system: str) -> str:
        """IT  인시던트 리포트를 생성합니다.
        Generate an incident report based on the issue and affected system."""
        # This is a placeholder implementation. In a real scenario, you would
        # implement logic to generate a detailed incident report.
        return f"""You  are an  IT incident response  specialist  at Acme Corp.
    Issue: {issue}
    Affected System: {affected_system}
    
    Please provide a detailed incident report including:
    1. Summary of the incident
    2. Impact assessment
    3. Recommended actions
    4. Priority Level (P1, P2, P3, P4)
    
    Write in Korean."""
    
    # TODO: Register policy_answer(question, doc_id) prompt
    @mcp.prompt("")
    async def policy_answer(question: str, doc_id: str) -> str:
        """Policy 문서를 참고하여 질문에 답변합니다.
        Answer questions about internal policy documents."""
        # This is a placeholder implementation. In a real scenario, you would
        # implement logic to retrieve the policy document and answer the question.
        # Resource URI(policy://{doc_id})를 넣어야 LLM/클라이언트가 해당 정책 Resource 를 불러와 근거로 쓴다 (EP13)
        return f"""You are a policy advisor.
    Answer  based **strictly**  on  the policy document.
    **Reference**: policy://{doc_id}
    **Question**: {question}
    Rules:
    1. ONLY use information from the document.
    2. Cite specific sections or clauses from the document when providing answers.
    3. If not found, clearly state so.
    Write in Korean."""
    
    # TODO: Register ticket_summary(ticket_type) prompt
    @mcp.prompt("")
    async def ticket_summary(ticket_type: str) -> str:
        """티켓 유형 작성 가이드를  제공합니다.
        
        Args:
            ticket_type: 티켓 유형  (incident, request, change 중 하나)
        
        Returns:
            Ticket  유형 작성 가이드
        """
        # This is a placeholder implementation. In a real scenario, you would
        # implement logic to generate a summary report based on ticket data.
        guide = {
            "incident": """인시던트 티켓 작성 가이드:
            1. 문제설명, 2.영향 범위,  3. 시작 시점, 4.재현방법,  5.우선순위""",
            "request": """서비스 요청 티켓 작성 가이드:
            1. 요청사항, 2.사유, 3. 희망 일정, 
            4. 승인 필요 여부""",
            "change": """변경 요청 티켓 작성 가이드:
            1. 변경 내용, 2. 변경 사유, 3. 영향 분석
            4. 롤백 계획, 5. 희망 일정""",
        }
        template = guide.get(ticket_type)
        if template is None:
            # 유효한 유형 목록을 함께 알려 주면 LLM 이 올바른 유형으로 다시 요청할 수 있다 (EP13)
            valid = ", ".join(guide.keys())
            return f"Unknown type: '{ticket_type}'. Valid: {valid}"
        return template
