"""구질 궤적 시각화: matplotlib 정적 3패널 PNG + plotly 인터랙티브 HTML"""
import os
import shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa
from pittch_line import run_all

# 모든 산출물은 repo 루트의 app-output 폴더로 출력 (실행 위치와 무관하게 동작)
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app-output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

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
_png_path = os.path.join(OUTPUT_DIR, "pittch-line.png")
plt.savefig(_png_path, dpi=130, facecolor="white")
print(f"saved {_png_path}")

# ============================ plotly 인터랙티브 ============================
import plotly.graph_objects as go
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
    title="야구 구질 3D 궤적 (드래그하여 회전, 우투수 기준)",
    scene=dict(xaxis_title="x 좌우 [m]", yaxis_title="y 투수→포수 [m]",
               zaxis_title="z 상하 [m]", aspectmode="data",
               camera=dict(eye=dict(x=1.6, y=-1.6, z=0.7))),
    legend=dict(x=0, y=1), width=950, height=700)
_html_path = os.path.join(OUTPUT_DIR, "pittch-line-v1-simulation-initialized.html")
fig2.write_html(_html_path, include_plotlyjs="cdn")
print(f"saved {_html_path}")

# 루트 index.html = 이 버전 HTML의 완전 복사본 (기본 주소로 최신본을 그대로 로드)
_index_path = os.path.join(OUTPUT_DIR, "index.html")
shutil.copyfile(_html_path, _index_path)
print(f"saved {_index_path}")
