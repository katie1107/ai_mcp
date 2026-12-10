"""TODO (Episode 7): Implement policy search tool with weighted relevance ranking."""
from __future__ import annotations
import json
from src.validation import  sanitize_query
import re
import yaml
from mcp.server.mcpserver import Context

def parse_frontmatter(content: str) -> tuple[dict, str]:
    """YAML frontmatter와 본문을 분리합니다. (예: title, tags, last_updated)"""
    pattern  =r"^---\s*\n(.*?)\n---\s*\n(.*)$"
    match =  re.match(pattern, content, re.DOTALL)
    if match:
        meta = yaml.safe_load(match.group(1)) or {}
        body  =  match.group(2)
        return  meta,  body
    return  {},content
    
def calculate_relevance(query: str, metadata: dict, body: str) -> float:
    """가중치 기반 관련도 점수를 계산합니다.    
    - 제목 매칭: x3
    - 태그 매칭: x2
    - 본문 매칭: 출현 횟수 x0.5 (최대 3점)
    """
    score = 0.0
    q = query.lower()
    
    # 제목 매칭
    if q in  metadata.get("title", "").lower():
        score += 3.0
        
    
    # 태그 매칭
    tags = [tag.lower() for tag in metadata.get("tags", [])]
    if q in tags:
        score += 2.0
            
    # 본문 매칭
    body_matching_count = body.lower().count(q)
    score += min(body_matching_count * 0.5, 3.0)
    
    return score

def extract_snippet(body: str, query: str, context_chars: int = 100) -> str:
    """본문에서 키워드 주변 텍스트를 추출합니다."""
    q = query.lower()
    body_lower = body.lower()
    index = body_lower.find(q)
    if index == -1:
        return body[:context_chars *2].strip() + "..." 
    start = max(0, index - context_chars )
    end = min(len(body), index + len(query) + context_chars)
    
    snippet = body[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(body):
        snippet += "..."
    
    return snippet

def register(mcp):
    @mcp.tool()
    async def search_policy(query: str, ctx: Context) -> str:
        """사내 정책 문서를 검색합니다.

        키워드를 기반으로 관련 정책 문서를 찾아 스니펫을 반환합니다.
        제목, 태그, 본문을 모두 검색하며, 관련도 순으로 정렬됩니다.

        Args:
            query: 검색 키워드 (예: "VPN", "재택근무", "비밀번호")
        """
        # TODO: Get AppContext from ctx
        app = ctx.request_context.lifespan_context["app"]
        app.policies
        logger = app.audit_logger
        start_time = logger.start_timer()
        
        try:
            # TODO: sanitize_query로 입력 검증
            sanitized =  sanitize_query(query)
            results: list[dict] = []

            for  policy_doc  in app.policies:
                if  not policy_doc.path.exists():
                    continue
                # TODO: parse_frontmatter()로 YAML 메타데이터/본문 분리
                content = policy_doc.path.read_text(encoding="utf-8")
                metadata,  body = parse_frontmatter(content)
                # TODO: calculate_relevance()로 가중치 점수 계산
                #       - 제목 매칭: x3
                #       - 태그 매칭: x2
                #       - 본문 매칭: 출현 횟수 x0.5 (최대 3점)
                score  =  calculate_relevance(sanitized, metadata, body)
                # TODO: extract_snippet()으로 키워드 주변 텍스트 추출
                snippet  =  extract_snippet(body, sanitized)
                if score  > 0:
                    results.append({
                        "slug": policy_doc.doc_id,
                        "title": metadata.get("title", policy_doc.doc_id),
                        "tags": metadata.get("tags", []),
                        # YAML은 2026-01-15를 date 객체로 읽으므로 JSON 직렬화를 위해 문자열로 변환
                        "last_updated": str(metadata.get("last_updated", "")),
                        "relevance_score": score,
                        "snippet": snippet,
                        "resource_uri": f"ops:{policy_doc.doc_id}"
                    })
        
            # TODO: 관련도 순 정렬 후 JSON 반환
            #       결과 필드: slug, title, tags, last_updated,
            #                  relevance_score, snippet, resource_uri
            results.sort(key=lambda x: x["relevance_score"], reverse=True)
            response = {
                "query": sanitized,
                "total_results": len(results),
                "results": results
            }
            if  not  results:
                response["suggestion"]  = "검색 결과가 없습니다.  다른  키워드를  시도해보세요."
                
            result_json  =  json.dumps(response, ensure_ascii=False, indent=2)
            await logger.log(
                action="tool_success",
                tool_name  ="search_policy",
                input_summary={'query':query},
                result_summary=result_json,
                success = True,
                duration_ms = logger.elapsed_ms(start_time)
            )
            return  result_json
        except Exception as e:
            await logger.log(
                action="tool_error",
                tool_name  ="search_policy",
                input_summary={'query':query},
                result_summary=f"Error: {e}",
                success = False,
                duration_ms = logger.elapsed_ms(start_time)
            )
            # 로그만 남기고 삼키면 원래 에러가 클라이언트에 전달되지 않는다
            raise
   
