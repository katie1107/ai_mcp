"""
TODO (Episode 16): 통합 테스트 — 시나리오 기반.

슬라이드에서 다룬 패턴:
  - 재고 검색 → 정책 확인 → 티켓 생성 시나리오
  - app_context fixture로 전체 시스템 조립
  - audit_logger로 로그 기록 확인

conftest.py에 app_context fixture를 먼저 구현한 후 테스트를 작성하세요.
"""
from __future__ import annotations

import json, pytest
from src.models import AppContext, Ticket


class TestInventoryWorkflow:
     def test_search_and_find_items(self, app_context:AppContext) -> None:
        # app_context.db에서 SQL LIKE 검색
        rows = app_context.db.execute("select * from inventory where lower(name) like ?",
                                ("%laptop%",)).fetchall()
        assert len(rows) >=1
        # SQL 이 lower(name) 으로 찾았으므로 확인도 소문자로 비교 ("Dell ... Laptop")
        assert  any("laptop" in dict(r)["name"].lower() for r in rows)

     def test_search_no_results(self, app_context) -> None:
        # 존재하지 않는 키워드 검색 → 결과 0개
        rows = app_context.db.execute("select * from inventory where lower(name) like ?",
                                         ("%spaceships%",)).fetchall()
        assert len(rows)==0

class TestTicketCreationWorkflow:
    def test_create_and_persist(self, app_context:AppContext) -> None:
     # Ticket 생성 → append_ticket → load_tickets
      ticket = Ticket(
        ticket_id="TKT-999",
        title="Test Ticket",
        body="test body",
        priority="low",
        status="open",
        created_at="2026-12-10"
      )
      app_context.append_ticket(ticket)
      tickets = app_context.load_tickets()
      assert len(tickets)  == 1
      assert tickets[0].ticket_id=="TKT-999"  

class TestEndToEndScenario:
  async def test_full_workflow(self, app_context:AppContext) -> None:
    # Step 1: 재고 검색 + logger.log    
    logger = app_context.audit_logger
    rows = app_context.db.execute("select * from inventory where lower(category) like ?",
                                         ("%electronics%",)).fetchall()
    assert len(rows) >= 1
    await logger.log(
      action="tool_call",
      tool_name="lookup_inventory",
      success=True,
      duration_ms=10,
      input_summary = {'query':'electronics'},
      result_summary ='Found 1 item'
    )
    # Step 2: 정책 확인
    policy  = next(
      (p for p in  app_context.policies if p.doc_id == "remote-work"),
      None
    )
    assert policy is not None
    
    # Step 3: 티켓 생성 + logger.log
    ticket  = Ticket(
        ticket_id="TKT-999",
        title="Test Ticket",
        body="test body",
        priority="low",
        status="open",
        created_at="2026-12-08"
    )
    app_context.append_ticket(ticket)
    
    await logger.log(
      action="tool_call",
      tool_name="create_ticket",
      success=True,
      duration_ms=10,
      input_summary = {'title':'Test Ticket','body':'Test body','priority':'low'},
      result_summary ='Created  ticket  TKT-999'
    ) 
    
    # Step 4: 로그 라인 수 확인 (2줄)
    lines = logger.log_file.read_text().strip().split("\n")
    assert len(lines) ==2
    
