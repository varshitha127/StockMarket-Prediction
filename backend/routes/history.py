from fastapi import APIRouter, HTTPException

from database import read_history

router = APIRouter()


@router.get("/history")
def history():
    try:
        df = read_history()
        records = df.to_dict(orient="records")
        return {"count": len(records), "data": records}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unable to load history: {exc}") from exc
