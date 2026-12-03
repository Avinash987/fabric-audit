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
        # TODO(learn): is 502 right? And why not just skip the broken node and
        # return what the other nodes said? Write your answer in the story notes.
        raise HTTPException(status_code=502, detail=str(e)) from e


@app.get("/observed")
def observed(links: Annotated[list[Link], Depends(observed_links)]) -> list[Link]:
    """What is actually cabled: one Link per cable, as reported over LLDP."""
    return links
