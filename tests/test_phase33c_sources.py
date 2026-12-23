import httpx
from research_system.news.v33c.sources import inspect_endpoint


def test_source_inspection_uses_head_without_redirect():
    calls=[]
    def response(request):
        calls.append(request.method)
        return httpx.Response(302,headers={"location":"https://example.org/other"})
    with httpx.Client(transport=httpx.MockTransport(response)) as client:
        r=inspect_endpoint(client,{"endpoint":"https://example.org/feed","kind":"RSS"})
    assert calls==["HEAD"] and r["activation"]=="inactive" and not r["feed_parsed"]
