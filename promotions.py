"""
qibar_project/promotions.py
憩Bay餐酒館 (Chill Bar) - 行銷活動看板、五星好評 NT$100 抵用券圖庫與核銷登記專區
"""

import os
import sqlite3
from datetime import datetime, timedelta
import pandas as pd
import streamlit as st

try:
    from db import get_connection
except ImportError:
    def get_connection():
        return sqlite3.connect("qibar.db", check_same_thread=False)

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")

VOUCHER_STYLES = [
    {
        "key": "midnight",
        "name": "🌙 款 A｜深夜微醺星夜金",
        "tag": "與店內評論 DM 同系列",
        "file": "voucher_100_midnight.png",
        "desc": "深海午夜藍搭配金霧星光與香檳金字體，與現有評論海報完美成套。",
    },
    {
        "key": "cream",
        "name": "☀️ 款 B｜憩金奶油紙感款",
        "tag": "CIS 品牌色・最省墨好印",
        "file": "voucher_100_cream.png",
        "desc": "奶油萊妮紙感搭配銅金與湖水綠雙框，送印實體紙本券最省墨，蓋店章與寫日期最清楚。",
    },
    {
        "key": "neon",
        "name": "🌿 款 C｜霓虹植栽微醺款",
        "tag": "店內霓虹植栽打卡牆風格",
        "file": "voucher_100_neon.png",
        "desc": "呼應店內招牌植栽牆與薄荷暖金霓虹燈框，用 LINE / IG 電子傳送最吸睛。",
    },
]

DEFAULT_PROMOTIONS = [
    (
        "⭐ 五星好評送炸物 ＋ 加碼 NT$100 二訪抵用券",
        "主推常駐",
        "邀請顧客於 Google 分享真實五星評論＋美照，出示畫面當場招待人氣炸物，再送 NT$100 二訪現金抵用券！",
        "現送「秘製甜不辣 or 香酥雞塊」乙份（二擇一）＋ NT$100 現金抵用券乙張",
        "1. 出示 Google 真實評論＋美照畫面即可兌換，每人限領乙次。\n"
        "2. NT$100 抵用券限下次消費滿 NT$500 折抵乙張，不得與買一送一或其他優惠併用，恕不找零、不兌現。\n"
        "3. 數量有限送完為止；須蓋店章或出示官方核發券面方為有效，本店保有活動最終解釋權。",
        "長期常駐活動",
        "進行中",
        1,
    ),
    (
        "🍺 週日～週四 台啤 18 天生啤 買 2 送 1",
        "平日限定",
        "週日至週四晚間限定生啤優惠，上班族下班小酌、球賽轉播聚會首選主推！",
        "台啤 18 天生啤（中杯 $250 / 大杯 $320）同杯型買 2 送 1",
        "1. 限週日～週四營業時間內用同品項、同杯型計算。\n"
        "2. 當日買二送一品項恕不額外與 NT$100 抵用券併用。",
        "每週日～週四 16:00–00:30",
        "進行中",
        1,
    ),
    (
        "🍱 超值微醺套餐 ＆ 飲品加價購專區",
        "全時段優惠",
        "主食配飲品超值組合，點購酒精或特調飲品再享銅板價下酒滷味與炸物加購！",
        "義麵＋無酒精大杯 $200｜義麵＋$250 調酒 $410｜一夜干豪飲組 $980｜飲品加購 +$60 滷味 / +$80 炸物 / +$195 烤雞翅",
        "1. 飲品加價購限點購調酒、生啤或特調茶飲搭配（軟性飲料除外）。\n"
        "2. $980 豪飲組含：烤午仔魚一夜干＋炸物雙拼（雞塊＆脆薯）＋大杯 18 天生啤 ×2。",
        "全時段供應",
        "進行中",
        0,
    ),
]


def init_promotions_tables():
    """建立行銷活動表與抵用券發放／核銷紀錄表，並寫入預設活動"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS promotions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            badge TEXT NOT NULL DEFAULT '熱門活動',
            summary TEXT NOT NULL DEFAULT '',
            reward TEXT NOT NULL DEFAULT '',
            rules TEXT NOT NULL DEFAULT '',
            period TEXT NOT NULL DEFAULT '長期活動',
            status TEXT NOT NULL DEFAULT '進行中',
            pinned INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS voucher_redemptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            voucher_code TEXT NOT NULL UNIQUE,
            customer_info TEXT NOT NULL DEFAULT '',
            style_name TEXT NOT NULL DEFAULT '款 A｜深夜微醺星夜金',
            issued_by TEXT NOT NULL DEFAULT '',
            issued_at TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT '未核銷',
            redeemed_at TEXT NOT NULL DEFAULT '',
            order_amount REAL NOT NULL DEFAULT 0,
            note TEXT NOT NULL DEFAULT ''
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM promotions")
    if cursor.fetchone()[0] == 0:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        for row in DEFAULT_PROMOTIONS:
            cursor.execute("""
                INSERT INTO promotions (title, badge, summary, reward, rules, period, status, pinned, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (*row, now_str))

    conn.commit()
    conn.close()


def get_promotions_df() -> pd.DataFrame:
    init_promotions_tables()
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM promotions ORDER BY pinned DESC, id ASC",
        conn,
    )
    conn.close()
    return df


def add_promotion(title: str, badge: str, summary: str, reward: str, rules: str, period: str, status: str = "進行中", pinned: bool = False):
    title = (title or "").strip()
    if not title:
        return
    init_promotions_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = get_connection()
    conn.execute("""
        INSERT INTO promotions (title, badge, summary, reward, rules, period, status, pinned, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        title,
        (badge or "門市活動").strip(),
        (summary or "").strip(),
        (reward or "").strip(),
        (rules or "").strip(),
        (period or "長期活動").strip(),
        status,
        1 if pinned else 0,
        now_str,
    ))
    conn.commit()
    conn.close()


def update_promotion(promo_id: int, title: str, badge: str, summary: str, reward: str, rules: str, period: str, status: str, pinned: bool):
    title = (title or "").strip()
    if not title:
        return
    init_promotions_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = get_connection()
    conn.execute("""
        UPDATE promotions
        SET title = ?, badge = ?, summary = ?, reward = ?, rules = ?, period = ?, status = ?, pinned = ?, updated_at = ?
        WHERE id = ?
    """, (
        title,
        (badge or "門市活動").strip(),
        (summary or "").strip(),
        (reward or "").strip(),
        (rules or "").strip(),
        (period or "長期活動").strip(),
        status,
        1 if pinned else 0,
        now_str,
        promo_id,
    ))
    conn.commit()
    conn.close()


def delete_promotion(promo_id: int):
    init_promotions_tables()
    conn = get_connection()
    conn.execute("DELETE FROM promotions WHERE id = ?", (promo_id,))
    conn.commit()
    conn.close()


def get_vouchers_df() -> pd.DataFrame:
    init_promotions_tables()
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM voucher_redemptions ORDER BY id DESC",
        conn,
    )
    conn.close()
    return df


def issue_voucher(customer_info: str, style_name: str, issued_by: str, valid_days: int = 60, note: str = "") -> str:
    init_promotions_tables()
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M")
    expiry_str = (now + timedelta(days=max(1, int(valid_days)))).strftime("%Y-%m-%d")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM voucher_redemptions")
    next_seq = cur.fetchone()[0]
    code = f"CB100-{now.strftime('%m%d')}-{next_seq:03d}"

    cur.execute("""
        INSERT INTO voucher_redemptions
            (voucher_code, customer_info, style_name, issued_by, issued_at, expiry_date, status, redeemed_at, order_amount, note)
        VALUES (?, ?, ?, ?, ?, ?, '未核銷', '', 0, ?)
    """, (
        code,
        (customer_info or "現場五星好評貴賓").strip(),
        style_name,
        (issued_by or "值班夥伴").strip(),
        now_str,
        expiry_str,
        (note or "").strip(),
    ))
    conn.commit()
    conn.close()
    return code


def set_voucher_status(voucher_id: int, status: str, order_amount: float = 0.0):
    init_promotions_tables()
    redeemed_at = datetime.now().strftime("%Y-%m-%d %H:%M") if status == "已核銷" else ""
    conn = get_connection()
    conn.execute("""
        UPDATE voucher_redemptions
        SET status = ?, redeemed_at = ?, order_amount = ?
        WHERE id = ?
    """, (status, redeemed_at, float(order_amount or 0), voucher_id))
    conn.commit()
    conn.close()


def delete_voucher_record(voucher_id: int):
    init_promotions_tables()
    conn = get_connection()
    conn.execute("DELETE FROM voucher_redemptions WHERE id = ?", (voucher_id,))
    conn.commit()
    conn.close()


def _load_asset_bytes(filename: str):
    path = os.path.join(ASSETS_DIR, filename)
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    return None


def render_promotions_page():
    init_promotions_tables()
    promos_df = get_promotions_df()
    vouchers_df = get_vouchers_df()

    st.markdown("## 📣 憩Bay 行銷活動看板 ＆ 五星好評 NT$100 抵用券專區")
    st.caption("集中管理店內促銷方案、下載／展示高清五星好評 NT$100 抵用券圖檔，並可追蹤電子／紙本抵用券發放與二訪核銷紀錄。")

    active_count = int((promos_df["status"] == "進行中").sum()) if not promos_df.empty else 0
    issued_count = len(vouchers_df)
    redeemed_count = int((vouchers_df["status"] == "已核銷").sum()) if not vouchers_df.empty else 0
    pending_count = int((vouchers_df["status"] == "未核銷").sum()) if not vouchers_df.empty else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("🔥 進行中行銷活動", f"{active_count} 檔", delta=f"共 {len(promos_df)} 檔方案")
    m2.metric("🎟️ 好評 $100 抵用券圖庫", "3 款風格", delta="1920×900 高解析 PNG")
    m3.metric("📤 已登記發出抵用券", f"{issued_count} 張", delta=f"待回訪 {pending_count} 張")
    m4.metric("✅ 已二訪核銷折抵", f"{redeemed_count} 張", delta=f"累積折抵 NT$ {redeemed_count * 100:,}")

    st.divider()

    tab_voucher, tab_qr, tab_campaigns, tab_redeem = st.tabs([
        "🎟️ 五星好評 $100 抵用券圖檔",
        "📱 現場掃碼評論立牌 (DM & QR)",
        "📣 行銷活動管理看板",
        "🧾 抵用券發放與核銷登記",
    ])

    # =========================================================================
    # Tab 1: 五星好評 NT$100 抵用券圖檔預覽與下載
    # =========================================================================
    with tab_voucher:
        st.markdown("### 🎟️ 五星好評專屬 NT$100 現金抵用券（官方高清圖檔）")
        st.caption("客人完成 Google 五星好評後，可直接下載圖片由 LINE / IG 傳送給客人，或列印成實體紙本券蓋店章發放。")

        mode_options = [v["name"] for v in VOUCHER_STYLES] + ["🖼️ 三款風格並排總覽"]
        chosen_mode = st.radio("選擇要預覽或下載的抵用券款式：", mode_options, horizontal=True)

        if chosen_mode == "🖼️ 三款風格並排總覽":
            for v in VOUCHER_STYLES:
                img_bytes = _load_asset_bytes(v["file"])
                st.markdown(f"#### {v['name']}　`{v['tag']}`")
                st.caption(v["desc"])
                if img_bytes:
                    st.image(img_bytes, use_container_width=True)
                    st.download_button(
                        label=f"⬇️ 下載【{v['name']}】高清 PNG 原圖 (1920×900)",
                        data=img_bytes,
                        file_name=v["file"],
                        mime="image/png",
                        key=f"dl_all_{v['key']}",
                    )
                st.divider()
        else:
            sel_v = next(v for v in VOUCHER_STYLES if v["name"] == chosen_mode)
            img_bytes = _load_asset_bytes(sel_v["file"])

            v_col1, v_col2 = st.columns([2.3, 1.1])
            with v_col1:
                if img_bytes:
                    st.image(img_bytes, use_container_width=True, caption=f"{sel_v['name']}（1920 × 900 px）")
                else:
                    st.error(f"找不到抵用券圖檔：{sel_v['file']}")

            with v_col2:
                st.markdown(f"""
                <div class="macaron-card" style="margin-bottom:14px;">
                    <span style="background:#FFF0F3;color:#E11D48;padding:4px 10px;border-radius:99px;font-size:12px;font-weight:800;">{sel_v['tag']}</span>
                    <h4 style="margin:10px 0 6px 0;">{sel_v['name']}</h4>
                    <p style="font-size:13px;color:#475569;line-height:1.6;margin-bottom:10px;">{sel_v['desc']}</p>
                    <hr style="border:0;border-top:1px solid #F1E5D8;margin:10px 0;">
                    <div style="font-size:12.5px;color:#334155;line-height:1.7;">
                        <b>📌 券面預設規則：</b><br>
                        • 下次消費滿 <b>NT$500</b> 折抵 <b>NT$100</b><br>
                        • 每筆訂單限用乙張，不與買一送一併用<br>
                        • 右欄附<b>店章核銷欄</b>、<b>有效期限欄</b>與<b>官方 IG QR Code</b>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                if img_bytes:
                    st.download_button(
                        label="⬇️ 下載此款高清 PNG 圖檔",
                        data=img_bytes,
                        file_name=sel_v["file"],
                        mime="image/png",
                        use_container_width=True,
                        key=f"dl_single_{sel_v['key']}",
                    )

    # =========================================================================
    # Tab 2: 現場掃碼評論立牌 (DM & Google Review QR Code)
    # =========================================================================
    with tab_qr:
        st.markdown("### 📱 吧檯／桌邊現場掃碼專區（可直接轉向給客人掃描）")
        q_left, q_right = st.columns([1.25, 1.15])

        with q_left:
            dm_bytes = _load_asset_bytes("promo_qr_dm.jpg")
            st.markdown("#### 🌟 官方五星評論活動海報 DM")
            if dm_bytes:
                st.image(dm_bytes, use_container_width=True)
                st.download_button(
                    label="⬇️ 下載官方評論活動 DM 海報 (.jpg)",
                    data=dm_bytes,
                    file_name="ChillBar_五星評論活動DM.jpg",
                    mime="image/jpeg",
                    use_container_width=True,
                )

        with q_right:
            st.markdown("#### 🔍 快速掃碼卡 ＆ 現場接待三步驟")
            qr_g_bytes = _load_asset_bytes("qr_google_review.png")
            qr_ig_bytes = _load_asset_bytes("qr_ig.png")

            qc1, qc2 = st.columns(2)
            with qc1:
                st.markdown("**⭐ Google 評論 QR Code**")
                if qr_g_bytes:
                    st.image(qr_g_bytes, use_container_width=True)
                    st.caption("請客人掃描留下五星好評＋美照")
            with qc2:
                st.markdown("**📸 追蹤 IG `@chillbarr222`**")
                if qr_ig_bytes:
                    st.image(qr_ig_bytes, use_container_width=True)
                    st.caption("追蹤官方 IG 掌握最新微醺活動")

            st.markdown("""
            <div class="macaron-card" style="margin-top:12px;">
                <h4 style="margin:0 0 8px 0;">🗣️ 外場／吧檯人員接待話術</h4>
                <p style="font-size:13.5px;color:#334155;line-height:1.75;margin:0;">
                    <b>1️⃣ 邀請評論：</b>「喜歡今天的餐點跟調酒嗎？幫我們掃這裡留個 Google 真實五星評論＋拍張美照，現場直接招待一份<b>秘製甜不辣或香酥雞塊</b>喔！」<br>
                    <b>2️⃣ 確認畫面：</b>客人出示評論畫面後，先幫客人點選招待炸物。<br>
                    <b>3️⃣ 發放抵用券：</b>「另外再加碼送您一張 <b>NT$100 二訪現金抵用券</b>，下次來消費滿 $500 就可以直接折 $100！」
                </p>
            </div>
            """, unsafe_allow_html=True)

    # =========================================================================
    # Tab 3: 行銷活動管理看板（新增／編輯／置頂／狀態切換）
    # =========================================================================
    with tab_campaigns:
        f_col1, f_col2 = st.columns([2, 1])
        with f_col1:
            st.markdown("### 📣 店內行銷活動一覽表")
        with f_col2:
            status_filter = st.selectbox("篩選活動狀態：", ["全部活動", "進行中", "籌備中", "已結束"])

        filtered_df = promos_df
        if status_filter != "全部活動" and not promos_df.empty:
            filtered_df = promos_df[promos_df["status"] == status_filter]

        if filtered_df.empty:
            st.info("目前沒有符合篩選條件的行銷活動。")
        else:
            for _, row in filtered_df.iterrows():
                pid = int(row["id"])
                is_pin = bool(row["pinned"])
                status_color = (
                    "#059669" if row["status"] == "進行中"
                    else ("#D97706" if row["status"] == "籌備中" else "#64748B")
                )
                status_bg = (
                    "#ECFDF5" if row["status"] == "進行中"
                    else ("#FFFBEB" if row["status"] == "籌備中" else "#F1F5F9")
                )
                rules_html = "<br>".join(
                    line for line in str(row["rules"]).splitlines() if line.strip()
                )
                pin_prefix = "📌 " if is_pin else ""

                st.markdown(f"""
                <div class="macaron-card" style="margin-bottom:12px;">
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                        <div>
                            <span style="background:#FFF0F3;color:#E11D48;padding:3px 10px;border-radius:99px;font-size:12px;font-weight:800;margin-right:6px;">{row['badge']}</span>
                            <span style="background:{status_bg};color:{status_color};padding:3px 10px;border-radius:99px;font-size:12px;font-weight:800;">● {row['status']}</span>
                        </div>
                        <span style="font-size:12px;color:#64748B;font-weight:600;">🕒 檔期：{row['period']} ｜ 更新：{row['updated_at']}</span>
                    </div>
                    <h3 style="margin:10px 0 6px 0;font-size:19px;">{pin_prefix}{row['title']}</h3>
                    <p style="font-size:14px;color:#334155;margin:0 0 8px 0;">{row['summary']}</p>
                    <div style="background:#FAF6F0;border-left:4px solid #FF6B8B;padding:8px 12px;border-radius:8px;font-size:13.5px;font-weight:700;color:#0F172A;margin-bottom:8px;">
                        🎁 優惠內容：{row['reward']}
                    </div>
                    <div style="font-size:12.5px;color:#475569;line-height:1.65;">
                        {rules_html}
                    </div>
                </div>
                """, unsafe_allow_html=True)

                with st.expander(f"✏️ 編輯或管理活動：{row['title']}"):
                    with st.form(f"edit_promo_form_{pid}"):
                        ec1, ec2, ec3 = st.columns([2, 1, 1])
                        e_title = ec1.text_input("活動名稱", value=row["title"])
                        e_badge = ec2.text_input("活動標籤", value=row["badge"])
                        e_status = ec3.selectbox(
                            "狀態",
                            ["進行中", "籌備中", "已結束"],
                            index=["進行中", "籌備中", "已結束"].index(row["status"])
                            if row["status"] in ["進行中", "籌備中", "已結束"] else 0,
                        )
                        e_reward = st.text_input("優惠／贈品重點", value=row["reward"])
                        e_period = st.text_input("活動檔期／適用時段", value=row["period"])
                        e_summary = st.text_area("活動簡介", value=row["summary"], height=68)
                        e_rules = st.text_area("注意事項與規則（每行一條）", value=row["rules"], height=95)
                        e_pin = st.checkbox("📌 置頂於活動看板最上方", value=is_pin)

                        b_save, b_del = st.columns([3, 1])
                        if b_save.form_submit_button("💾 儲存活動修改", use_container_width=True):
                            update_promotion(pid, e_title, e_badge, e_summary, e_reward, e_rules, e_period, e_status, e_pin)
                            st.success("已更新行銷活動！")
                            st.rerun()
                        if b_del.form_submit_button("🗑️ 刪除此活動", use_container_width=True):
                            delete_promotion(pid)
                            st.warning("已刪除該活動。")
                            st.rerun()

        st.divider()
        st.markdown("### ➕ 新增行銷活動方案")
        with st.form("add_promo_form", clear_on_submit=True):
            nc1, nc2, nc3 = st.columns([2, 1, 1])
            n_title = nc1.text_input("活動標題 *", placeholder="例：🎄 聖誕微醺週・特調第二杯半價")
            n_badge = nc2.text_input("活動標籤", value="限時活動")
            n_status = nc3.selectbox("初始狀態", ["進行中", "籌備中", "已結束"])
            n_reward = st.text_input("優惠／贈品重點 *", placeholder="例：指定聖誕特調第二杯 5 折")
            n_period = st.text_input("活動檔期／適用時段", value="即日起～月底")
            n_summary = st.text_area("活動簡介与外場推廣重點", height=68, placeholder="簡短說明活動賣點，方便全體員工統一話術")
            n_rules = st.text_area("注意事項與使用限制", height=85, placeholder="1. 每桌限兌換乙次\n2. 不與其他優惠併用")
            n_pin = st.checkbox("📌 置頂顯示", value=True)

            if st.form_submit_button("🚀 發布新行銷活動", use_container_width=True):
                if n_title.strip():
                    add_promotion(n_title, n_badge, n_summary, n_reward, n_rules, n_period, n_status, n_pin)
                    st.success(f"🎉 已新增活動【{n_title}】！")
                    st.rerun()
                else:
                    st.error("請輸入活動標題！")

    # =========================================================================
    # Tab 4: 抵用券發放與二訪核銷登記簿
    # =========================================================================
    with tab_redeem:
        st.markdown("### 🧾 五星好評 NT$100 抵用券・發放與核銷登記簿")
        st.caption("當透過 LINE / IG 傳送電子抵用券或發出紙本券時，可在此產生專屬券號並記錄核銷狀態，避免截圖重複使用。")

        with st.form("issue_voucher_form", clear_on_submit=True):
            ic1, ic2, ic3, ic4 = st.columns([1.5, 1.5, 1, 1])
            v_cust = ic1.text_input("顧客稱呼／手機末三碼／IG", placeholder="例：王先生 889 / @lin_123")
            v_style = ic2.selectbox("發放券款", [v["name"] for v in VOUCHER_STYLES])
            v_staff = ic3.text_input("經手人員", value="Orion")
            v_days = ic4.number_input("有效天數", min_value=7, max_value=365, value=60, step=15)
            v_note = st.text_input("備註（選填）", placeholder="例：Google 五星評論＋附甜不辣照片，已LINE傳圖")

            if st.form_submit_button("🎟️ 登記發出一張 NT$100 好評抵用券", use_container_width=True):
                code = issue_voucher(v_cust, v_style, v_staff, int(v_days), v_note)
                st.success(f"✅ 已建立抵用券紀錄！專屬券號：**{code}**")
                st.rerun()

        vouchers_df = get_vouchers_df()
        if vouchers_df.empty:
            st.info("目前尚無登記發出的抵用券紀錄。上方表單送出後即可在此追蹤核銷狀態。")
        else:
            disp = vouchers_df[[
                "voucher_code", "status", "customer_info", "style_name",
                "issued_by", "issued_at", "expiry_date", "redeemed_at", "order_amount", "note"
            ]].copy()
            disp.columns = [
                "抵用券號", "狀態", "顧客資訊", "款式",
                "發放人員", "發放時間", "有效期限", "核銷時間", "二訪消費額", "備註"
            ]
            st.dataframe(disp, use_container_width=True, hide_index=True)

            st.markdown("#### ⚡ 快速核銷／狀態更新")
            rc1, rc2, rc3, rc4 = st.columns([2, 1.2, 1.2, 1])
            options = [
                f"{r['voucher_code']}｜{r['customer_info']}（{r['status']}）"
                for _, r in vouchers_df.iterrows()
            ]
            chosen_idx = rc1.selectbox("選擇抵用券號：", range(len(options)), format_func=lambda i: options[i])
            sel_row = vouchers_df.iloc[chosen_idx]
            sel_id = int(sel_row["id"])
            ord_amt = rc2.number_input("二訪結帳金額 (滿$500可折)", min_value=0, value=max(500, int(sel_row["order_amount"] or 500)), step=50)

            with rc3:
                st.write("")
                st.write("")
                if sel_row["status"] != "已核銷":
                    if st.button("✅ 標記為已核銷", key=f"redeem_btn_{sel_id}", use_container_width=True):
                        set_voucher_status(sel_id, "已核銷", ord_amt)
                        st.success(f"已完成券號 {sel_row['voucher_code']} 核銷折抵 NT$100！")
                        st.rerun()
                else:
                    if st.button("↩️ 改回未核銷", key=f"unredeem_btn_{sel_id}", use_container_width=True):
                        set_voucher_status(sel_id, "未核銷", 0)
                        st.info(f"已將 {sel_row['voucher_code']} 恢復為未核銷。")
                        st.rerun()

            with rc4:
                st.write("")
                st.write("")
                if st.button("🗑️ 刪除紀錄", key=f"del_v_{sel_id}", use_container_width=True):
                    delete_voucher_record(sel_id)
                    st.warning("已刪除該筆抵用券紀錄。")
                    st.rerun()
