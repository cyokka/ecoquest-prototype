import json
from datetime import datetime, date
from pathlib import Path
import streamlit as st

CO2 = {
    "bottle": {"label": "マイボトル", "kg": 0.10},
    "stairs": {"label": "階段", "kg": 0.02},
    "lights": {"label": "照明OFF(30分)", "kg": 0.01},
}

DATA_FILE = Path("ecoquest_state.json")

def today_key():
    return date.today().isoformat()

def load_state():
    if not DATA_FILE.exists():
        return {"total": 0.0, "days": {}}
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"total": 0.0, "days": {}}

def save_state(state):
    DATA_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

def ensure_today(state):
    k = today_key()
    state.setdefault("days", {})
    state["days"].setdefault(k, {"total": 0.0, "log": []})

def add_action(state, key):
    ensure_today(state)
    a = CO2[key]
    now = datetime.now().strftime("%H:%M")
    state["days"][today_key()]["total"] += a["kg"]
    state["total"] += a["kg"]
    state["days"][today_key()]["log"].append(
        {"label": a["label"], "kg": a["kg"], "time": now, "totalAfter": state["total"]}
    )
    return a  # 今回の追加分を返す

def go(screen: str):
    st.session_state.screen = screen
    st.rerun()

st.set_page_config(page_title="EcoQuest（試作）", page_icon="🌿", layout="centered")

# 初期化
if "state" not in st.session_state:
    st.session_state.state = load_state()
    ensure_today(st.session_state.state)

if "screen" not in st.session_state:
    st.session_state.screen = "home"

if "last_added" not in st.session_state:
    st.session_state.last_added = None

state = st.session_state.state
ensure_today(state)
k = today_key()

# ====== Screens ======
if st.session_state.screen == "home":
    st.title("EcoQuest（試作）")
    st.caption("環境貢献の可視化：CO₂削減量（※係数はプロトタイプ用の仮値）")

    c1, c2 = st.columns(2)
    c1.metric("今日の削減量", f"{state['days'][k]['total']:.2f} kg-CO₂e")
    c2.metric("累計の削減量", f"{state['total']:.2f} kg-CO₂e")

    st.divider()
    st.button("行動を記録する", use_container_width=True, on_click=go, args=("actions",))

    st.subheader("履歴（今日）")
    logs = list(state["days"][k]["log"])
    if not logs:
        st.write("まだ記録がありません")
    else:
        for item in reversed(logs):
            st.write(f"**{item['label']}**  +{item['kg']:.2f} kg-CO₂e（{item['time']}） / 累計: {item['totalAfter']:.2f}")

    st.divider()
    if st.button("リセット（保存データを削除）"):
        if DATA_FILE.exists():
            DATA_FILE.unlink()
        st.session_state.state = {"total": 0.0, "days": {k: {"total": 0.0, "log": []}}}
        save_state(st.session_state.state)
        st.rerun()

elif st.session_state.screen == "actions":
    st.title("行動を記録")
    st.caption("ボタンを押すと、CO₂削減量が加算されます（仮値）")

    cols = st.columns(3)
    actions = [("bottle", "マイボトル"), ("stairs", "階段"), ("lights", "照明OFF(30分)")]
    for i, (key, label) in enumerate(actions):
        with cols[i]:
            if st.button(f"{label} を記録", use_container_width=True):
                added = add_action(state, key)
                save_state(state)
                st.session_state.last_added = added
                go("result")

    st.button("戻る", on_click=go, args=("home",))

elif st.session_state.screen == "result":
    st.title("記録しました！")

    added = st.session_state.last_added
    if added:
        st.success(f"{added['label']}： +{added['kg']:.2f} kg-CO₂e")
    st.write(f"今日の削減量： **{state['days'][k]['total']:.2f} kg-CO₂e**")
    st.write(f"累計の削減量： **{state['total']:.2f} kg-CO₂e**")

    st.button("ホームへ戻る", use_container_width=True, on_click=go, args=("home",))
