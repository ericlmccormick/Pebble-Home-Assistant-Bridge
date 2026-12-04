"""Send fictional demo data through the released watch app's AppMessage interface."""
import datetime as dt
import json
import struct
import subprocess
import sys
import time
import zipfile
import zlib


app, pbw, scene = sys.argv[1:]
with zipfile.ZipFile(pbw) as package:
    app_info = json.loads(package.read("appinfo.json"))
keys = app_info["appKeys"]


def send(**values):
    args = ["pebble", "send-app-message", "--emulator", "emery", "--vnc",
            "--app-uuid", app_info["uuid"]]
    typed_values = {}
    for name, value in values.items():
        if isinstance(value, bytes):
            flag, value = "--bytes", value.hex()
        elif isinstance(value, int):
            flag = "--uint" if value > 0x7FFFFFFF else "--int"
        else:
            flag = "--string"
        typed_values.setdefault(flag, []).append(f"{keys[name]}={value}")
    for flag, entries in typed_values.items():
        args.extend([flag, *entries])
    subprocess.run(args, check=True, timeout=25)
    time.sleep(0.2)


def setup_calendar():
    now = dt.datetime.now(dt.timezone.utc)
    tomorrow = (now + dt.timedelta(days=1)).replace(hour=9, minute=0, second=0)
    samples = [
        (now + dt.timedelta(minutes=25), "Design review", 2),
        (now + dt.timedelta(hours=2), "Pick up library books", 4),
        (tomorrow, "Coffee with Sam", 1),
        (tomorrow + dt.timedelta(hours=3), "Team planning", 2),
        (tomorrow + dt.timedelta(hours=8), "Evening walk", 3),
        (tomorrow + dt.timedelta(days=2), "Grocery pickup", 4),
    ]
    events = [struct.pack("<II56sB", int(start.timestamp()),
                          int(start.timestamp()) + 1800, title.encode(), color)
              for start, title, color in samples]
    send(THEME_MODE=0)
    if app == "next-up-agenda":
        send(WEATHER_FORECAST=b"".join(
            struct.pack("<IbbB", int((tomorrow + dt.timedelta(days=offset, hours=3)).timestamp()),
                        18 + offset, 9 + offset, 2)
            for offset in (-1, 0, 1, 2)
        ))
    for offset in range(0, len(events), 2):
        message = dict(TOTAL_EVENTS=len(events), CHUNK_INDEX=offset // 2,
                       EVENT_DATA=b"".join(events[offset:offset + 2]))
        if app == "next-up-agenda":
            message.update(SYNC_ID=101, SYNC_CHECKSUM=zlib.adler32(b"".join(events)))
        send(**message)


def forecast():
    now = dt.datetime.now(dt.timezone.utc)
    rows = []
    for index in range(48):
        at = now + dt.timedelta(hours=index)
        rain = max(0, 70 - abs(index % 20 - 11) * 8)
        condition = 500 if rain >= 45 else 801 if rain else 800
        label = str(at.hour % 12 or 12) + ("a" if at.hour < 12 else "p")
        rows.append(struct.pack("<4s7sHHBBHB", label.encode(),
                                str(61 + (index + 3) % 11).encode(),
                                7 + index % 9, 14 + index % 12, rain,
                                2 if 7 <= at.hour < 19 else 0,
                                condition, int(not 7 <= at.hour < 19)))
    for offset in range(0, len(rows), 6):
        send(TRANSFER_ID=101, TRANSFER_PART=1 + offset // 6,
             TRANSFER_COUNT=len(rows), FORECAST_BLOB=b"".join(rows[offset:offset + 6]),
             FORECAST_TIMESTAMP=int(now.timestamp()), COLOR_MODE="day",
             LOCATION_NAME="Sample forecast", GUSTS_ENABLED=1)


if app == "timeline-wx":
    if scene == "alert":
        send(STATUS_LEVEL=1, STATUS_TEXT="Sample alert: Strong winds this afternoon. Secure loose outdoor items and check your local forecast before travel.")
    else:
        forecast()
elif app in {"next-up-agenda", "7day-ics-calendar"}:
    if scene == "detail":
        detail = {"DETAIL_TEXT": "Location: Studio A\n\nReview the sample calendar and next steps."}
        if app == "next-up-agenda":
            detail["DETAIL_TOKEN"] = 1
        send(**detail)
    else:
        setup_calendar()
elif app == "kineticast":
    send(TEMP_CURRENT=68, TEMP_HIGH=72, TEMP_LOW=56, CONDITIONS="02d",
         UV_INDEX=3, DAY1_HIGH=72, DAY1_LOW=56, DAY1_ICON="02d",
         DAY2_HIGH=69, DAY2_LOW=55, DAY2_ICON="10d",
         DAY3_HIGH=71, DAY3_LOW=57, DAY3_ICON="01d",
         NEXT_EVENT_STATUS=1, NEXT_EVENT_TITLE="Design review",
         NEXT_EVENT_START=int(time.time()) + 1500,
         DEFAULT_VIEW=int(scene))
elif app == "wisp":
    if scene == "agent":
        send(COMMAND="AGENT_INFO", AGENT_NAME="Universal AI")
    else:
        send(COMMAND="TEXT_RESPONSE_NO_AUDIO",
             TEXT="For a sunny afternoon, try a 30-minute walk through the park. Bring water and take the shaded route if it feels warm.")
elif app == "control-center":
    if scene == "day":
        send(COMMAND="SETTINGS", THEME_MODE_CODE=0)
    elif scene == "light":
        send(COMMAND="CTRL_DETAIL_OPEN", CTRL_INDEX=0)
        send(COMMAND="CTRL_DETAIL_STATE", CTRL_INDEX=0, CTRL_STATUS="on",
             CTRL_SUBTITLE="On · 65%", CTRL_LEVEL=65, CTRL_ADJUSTABLE=1)
    else:
        devices = [
            ("Reading Lamp", "Living Room", 1, "on", "On · 65%"),
            ("Ceiling Fan", "Living Room", 3, "on", "On · 40%"),
            ("Window Shade", "Living Room", 4, "closed", "Closed"),
            ("Desk Lamp", "Office", 1, "off", "Off"),
            ("Air Purifier", "Office", 2, "on", "On"),
        ]
        for index, (name, room, kind, _, _) in enumerate(devices):
            send(COMMAND="CTRL_ROW", CTRL_INDEX=index, CTRL_NAME=name,
                 CTRL_ROOM=room, CTRL_KIND=kind)
        send(COMMAND="CTRL_DONE", CTRL_TOTAL=len(devices), CTRL_REV=101)
        for index, (_, _, _, status, subtitle) in enumerate(devices):
            send(COMMAND="CTRL_STATE", CTRL_INDEX=index, CTRL_STATUS=status,
                 CTRL_SUBTITLE=subtitle, CTRL_REV=101)
        send(COMMAND="CTRL_ACTION_DONE", CTRL_STATUS=" ")
