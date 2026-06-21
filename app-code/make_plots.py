"""구질 궤적 시각화: matplotlib 정적 3패널 PNG + plotly 인터랙티브 HTML"""
import os
import shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa
from pittch_line import run_all

res = run_all()

# ============================ matplotlib 3패널 ============================
fig = plt.figure(figsize=(18, 6))
fig.patch.set_facecolor("white")

# --- (1) 3D 궤적 ---
ax = fig.add_subplot(1, 3, 1, projection="3d")
for name, r in res.items():
    ax.plot(r["x"], r["y"], r["z"], color=r["color"], lw=2.2, label=name)
ax.scatter([0], [0], [r["z"][0]], color="black", s=30)
ax.text(0, 0, res["4-Seam Fastball"]["z"][0] + 0.1, "release", fontsize=8)
ax.set_xlabel("x  Horizontal [m]")
ax.set_ylabel("y  Pitcher to Catcher [m]")
ax.set_zlabel("z  Vertical [m]")
ax.set_title("3D Trajectory")
ax.view_init(elev=12, azim=-72)
ax.legend(fontsize=7, loc="upper left")

# --- (2) 측면도: 낙폭 (y-z 평면) ---
ax2 = fig.add_subplot(1, 3, 2)
for name, r in res.items():
    ax2.plot(r["y"], r["z"], color=r["color"], lw=2.2, label=name)
ax2.set_xlabel("y  Pitcher to Catcher [m]")
ax2.set_ylabel("z  Height [m]")
ax2.set_title("Side View - Vertical Drop")
ax2.grid(alpha=0.3)

# --- (3) 포수 시점: 좌우 break (x-z 평면) ---
ax3 = fig.add_subplot(1, 3, 3)
for name, r in res.items():
    ax3.plot(r["x"] * 100, r["z"] * 100, color=r["color"], lw=2.2, label=name)
    ax3.scatter(r["x"][-1] * 100, r["z"][-1] * 100, color=r["color"], s=45, zorder=5)
# 스트라이크존 (대략 폭 43cm, 높이 46~106cm)
from matplotlib.patches import Rectangle
ax3.add_patch(Rectangle((-21.5, 46), 43, 60, fill=False, ls="--", ec="gray"))
ax3.set_xlabel("x  Horizontal [cm]")
ax3.set_ylabel("z  Height [cm]")
ax3.set_title("Catcher View - Horizontal Break (dot=arrival)")
ax3.set_aspect("equal", adjustable="datalim")
ax3.grid(alpha=0.3)
ax3.legend(fontsize=7)

plt.tight_layout()
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app-output")
os.makedirs(OUTPUT_DIR, exist_ok=True)
_html_path = os.path.join(OUTPUT_DIR, "pittch-line-v003-catcher-view-presets.html")
_png_path = os.path.join(OUTPUT_DIR, "pittch-line.png")
plt.savefig(_png_path, dpi=130, facecolor="white")
print(f"saved {_png_path}")

# ============================ plotly 인터랙티브 ============================
import plotly.graph_objects as go

# ---------------------------------------------------------------------------
# 시점(카메라) 프리셋
#   eye    : 카메라 위치 (scene 정규화 좌표; 부호가 어느 축 끝에서 보는지를 결정)
#   center : 바라보는 중심
#   up     : 화면의 '위' 방향 (z=상하를 위로 두면 자연스러움)
#
#   좌표계: +y=투수→포수, +z=위, +x=포수 시점 오른쪽
#   - 포수 시점  : +y 끝(홈플레이트 뒤)에서 -y(투수)를 바라봄  -> eye.y 양수
#   - 투수 뒤 시점: -y 끝(투수 뒤)에서 +y(포수)를 바라봄       -> eye.y 음수 (중계 센터 카메라와 유사)
#   - 1루 측면   : +x 쪽에서 바라봄
#   - 위에서     : +z 위에서 내려다봄 (up을 +y로 두어 투구 방향이 화면 위로)
# ---------------------------------------------------------------------------
_UP_Z = dict(x=0, y=0, z=1)
_CENTER = dict(x=0, y=0, z=0)
CAMERAS = {
    "포수 시점":    dict(eye=dict(x=0.0, y=2.4, z=0.15), up=_UP_Z, center=_CENTER),
    "투수 뒤 시점": dict(eye=dict(x=0.0, y=-2.4, z=0.15), up=_UP_Z, center=_CENTER),
    "1루 측면":    dict(eye=dict(x=2.4, y=0.0, z=0.30), up=_UP_Z, center=_CENTER),
    "위에서":      dict(eye=dict(x=0.0, y=0.0, z=2.6), up=dict(x=0, y=1, z=0), center=_CENTER),
}

fig2 = go.Figure()
for name, r in res.items():
    fig2.add_trace(go.Scatter3d(
        x=r["x"], y=r["y"], z=r["z"], mode="lines",
        line=dict(width=6, color=r["color"]), name=name,
        hovertemplate=f"<b>{name}</b><br>x=%{{x:.2f}} y=%{{y:.2f}} z=%{{z:.2f}}<extra></extra>"))
    fig2.add_trace(go.Scatter3d(
        x=[r["x"][-1]], y=[r["y"][-1]], z=[r["z"][-1]], mode="markers",
        marker=dict(size=4, color=r["color"]), showlegend=False))
fig2.update_layout(
    title="야구 구질 3D 궤적 (버튼으로 시점 전환, 우투수 기준)",
    scene=dict(xaxis_title="x 좌우 [m]", yaxis_title="y 투수→포수 [m]",
               zaxis_title="z 상하 [m]", aspectmode="data",
               dragmode="turntable",                 # 드래그해도 화면이 눕지 않음(상하 고정)
               camera=CAMERAS["포수 시점"]),           # 기본을 포수 시점으로
    legend=dict(x=0, y=1), autosize=True, margin=dict(l=0, r=0, t=48, b=0),
    updatemenus=[dict(
        type="buttons", direction="right", showactive=True,
        x=0.5, y=1.02, xanchor="center", yanchor="bottom",
        pad=dict(t=2, b=2),
        buttons=[dict(label=name, method="relayout",
                      args=[{"scene.camera": cam}])
                 for name, cam in CAMERAS.items()],
    )])
fig2.write_html(
    _html_path,
    include_plotlyjs="cdn",
    full_html=True,
    default_width="100%",
    default_height="100vh",
    config={"responsive": True},
)
# 브라우저 기본 여백 제거 → 상하좌우 빈 공간 없이 꽉 채움
with open(_html_path, encoding="utf-8") as f:
    _html = f.read()
_html = _html.replace("<head>", "<head><style>html,body{margin:0;padding:0;height:100%;overflow:hidden;}</style>", 1)
with open(_html_path, "w", encoding="utf-8") as f:
    f.write(_html)
print(f"saved {_html_path}")
_index_path = os.path.join(OUTPUT_DIR, "index.html")
shutil.copyfile(_html_path, _index_path)
print(f"saved {_index_path}")
