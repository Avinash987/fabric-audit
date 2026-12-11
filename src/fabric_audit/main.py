from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from fabric_audit.collector import CollectorError, collect_from_lab
from fabric_audit.models import Link

app = FastAPI(title="Fabric Audit API")


@app.get("/healthz")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


def observed_links() -> list[Link]:
    """Ask the running lab. Tests swap this out with app.dependency_overrides."""
    try:
        return collect_from_lab()
    except CollectorError as e:
        # 502, not 500: our code is fine, a node we depend on didn't answer.
        # No partial list: a missing cable must mean "not cabled", never "couldn't look".
        raise HTTPException(status_code=502, detail=str(e)) from e


@app.get("/observed")
def observed(links: Annotated[list[Link], Depends(observed_links)]) -> list[Link]:
    """What is actually cabled: one Link per cable, as reported over LLDP."""
    return links
