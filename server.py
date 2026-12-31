import os
import re
from threading import RLock

from flask import Flask, abort, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-private-secret")
socketio = SocketIO(app, async_mode="threading", cors_allowed_origins="*")

rooms = {}
sid_rooms = {}
lock = RLock()
MAX_PARTICIPANTS = 3

@app.get("/")
def health():
    return "ScreenShare signaling server is running."

@app.get("/room/<code>")
def room_page(code):
    code = code.upper()
    if not re.fullmatch(r"[A-Z0-9]{10}", code):
        abort(404)
    mode = request.args.get("mode", "join")
    if mode not in ("host", "join"):
        abort(400)
    return render_template("room.html", room=code, mode=mode)

@socketio.on("join-room")
def join_existing_room(data):
    data = data or {}
    code = str(data.get("room", "")).upper()
    name = str(data.get("name", "Guest")).strip()[:25] or "Guest"
    is_host = data.get("host") is True

    if not re.fullmatch(r"[A-Z0-9]{10}", code):
        emit("error-message", "Invalid room code.")
        return

    with lock:
        if request.sid in sid_rooms:
            emit("error-message", "You are already connected to a room.")
            return

        if is_host:
            if code in rooms:
                emit("error-message", "This room already exists. Create another room.")
                return
            rooms[code] = {"host": request.sid, "members": {}}
        elif code not in rooms:
            emit("error-message", "Room not found. Ask the host to open the room first.")
            return

        room = rooms[code]
        if len(room["members"]) >= MAX_PARTICIPANTS:
            if is_host:
                rooms.pop(code, None)
            emit("error-message", "Room is full (maximum three participants).")
            return

        room["members"][request.sid] = name
        sid_rooms[request.sid] = code
        existing = [
            {"id": sid, "name": member_name}
            for sid, member_name in room["members"].items()
            if sid != request.sid
        ]

    join_room(code)
    emit("room-joined", {
        "room": code,
        "self": request.sid,
        "name": name,
        "participants": existing
    })
    socketio.emit(
        "participant-joined",
        {"id": request.sid, "name": name},
        to=code,
        skip_sid=request.sid
    )

@socketio.on("signal")
def relay_signal(data):
    data = data or {}
    code = data.get("room")
    target = data.get("target")
    signal = data.get("signal")
    if not isinstance(signal, dict):
        return

    with lock:
        room = rooms.get(code)
        if not room or request.sid not in room["members"]:
            return
        if target not in room["members"] or target == request.sid:
            return

    socketio.emit("signal", {"sender": request.sid, "signal": signal}, to=target)

@socketio.on("chat-message")
def chat_message(data):
    data = data or {}
    code = data.get("room")
    message = str(data.get("message", "")).strip()[:1000]
    if not message:
        return
    with lock:
        room = rooms.get(code)
        if not room or request.sid not in room["members"]:
            return
        name = room["members"][request.sid]
    socketio.emit("chat-message", {"name": name, "message": message}, to=code)

@socketio.on("screen-stopped")
def screen_stopped(data):
    code = (data or {}).get("room")
    with lock:
        room = rooms.get(code)
        if not room or request.sid not in room["members"]:
            return
    socketio.emit("screen-stopped", {"id": request.sid}, to=code, skip_sid=request.sid)

@socketio.on("disconnect")
def handle_disconnect():
    with lock:
        code = sid_rooms.pop(request.sid, None)
        if not code:
            return
        room = rooms.get(code)
        if not room:
            return
        was_host = room["host"] == request.sid
        room["members"].pop(request.sid, None)
        if was_host:
            rooms.pop(code, None)
        elif not room["members"]:
            rooms.pop(code, None)

    if was_host:
        socketio.emit("host-disconnected", {}, to=code)
    else:
        socketio.emit("participant-left", {"id": request.sid}, to=code)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5001"))
    socketio.run(app, host="0.0.0.0", port=port, debug=False, allow_unsafe_werkzeug=True)
