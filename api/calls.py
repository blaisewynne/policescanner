import io
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime
from curl_cffi import requests
from faster_whisper import WhisperModel
from mutagen.mp4 import MP4
from models import RadioMessages
from database import get_db

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://example.com",
}


model = WhisperModel("large", device="cpu", compute_type="int8")

async def create_message_entry(db: AsyncSession, channel: str, transcript: str, state: str, city: str, time_occured: datetime, file_url: str):
    async for db in get_db():
        db_item = RadioMessages(channel=channel, transcript=transcript, state=state, city=city, time_occured=time_occured, file_url=file_url)
        db.add(db_item)
        await db.commit()
        await db.refresh(db_item)
        return db_item

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from models import RadioMessages


async def read_recent_messages(db: AsyncSession):
    stmt = (
        select(
            RadioMessages.uuid,
            RadioMessages.channel,
            RadioMessages.transcript,
            RadioMessages.state,
            RadioMessages.city,
            RadioMessages.time_occured,
            RadioMessages.file_url,
        )
        .order_by(desc(RadioMessages.time_occured)).limit(10)
    )
    result = await db.execute(stmt)
    return result.all()


async def grab_stations():
    while True:
        response = requests.get(
            "https://api.openmhz.com/systems",
            headers=headers,
            impersonate="firefox"
        )
        if response.status_code == 200:
            break
            
    data = response.json().get("systems", [])
    stations = []
    for d in data:
        if d.get("active") and "Police" in (d.get("description") or ""):
            stations.append({
                "state": d.get("state"),
                "city": d.get("city"),
                "station_name": d.get("shortName")
            })
    return stations

async def grab_incidents():
    stations = await grab_stations()
    for station in stations:
        while True:
            response = requests.get(
                f"https://api.openmhz.com/{station.get('station_name')}/calls",
                headers=headers,
                impersonate="firefox"
            )
            if response.status_code == 200:
                break
        data = response.json().get("calls", [])
        urls = [{item["url"]: item["time"]} for item in data]
        
        for url in urls:
            for link, time in url.items():
                response = requests.get(link, headers=headers)
                if response.status_code == 200:
                    audio = io.BytesIO(response.content)
                    segments, info = model.transcribe(audio, beam_size=5)
                    transcript = " ".join(segment.text.strip() for segment in segments).strip()
                    if len(transcript) > 10:
                        await create_message_entry(db=get_db(), channel=station.get("station_name"), transcript=transcript, state=station.get("state"), city=station.get("city"), time_occured=datetime.fromisoformat(time), file_url=link)