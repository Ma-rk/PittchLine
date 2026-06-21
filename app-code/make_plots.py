"""구질 궤적 시각화: matplotlib 정적 3패널 PNG + plotly 인터랙티브 HTML"""
import os
import shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa
from pittch_line import run_all, FLIGHT_DISTANCE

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
_html_path = os.path.join(OUTPUT_DIR, "pittch-line-v005-pitcher-3d-armslots.html")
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

# 각 시점: camera + 축 비율.
#  - 포수/투수 뒤: 정면 뷰가 부감으로 뭉개지지 않도록 aspectmode='manual'로 y축을 압축
#    (실제 거리 비율은 왜곡되지만 좌우 break·상하 drop이 정면에서 보임)
#  - 측면/위에서: 실제 비율(aspectmode='data') 유지
_ASPECT_FRONT = dict(x=1.0, y=2.2, z=1.0)
VIEWS = {
    "포수 시점":    dict(camera=dict(eye=dict(x=0.0, y=1.9, z=0.25), up=_UP_Z, center=_CENTER),
                     aspectmode="manual", aspectratio=_ASPECT_FRONT),
    "투수 뒤 시점": dict(camera=dict(eye=dict(x=0.0, y=-1.9, z=0.25), up=_UP_Z, center=_CENTER),
                     aspectmode="manual", aspectratio=_ASPECT_FRONT),
    "1루 측면":    dict(camera=dict(eye=dict(x=2.4, y=0.0, z=0.30), up=_UP_Z, center=_CENTER),
                     aspectmode="data", aspectratio=None),
    "위에서":      dict(camera=dict(eye=dict(x=0.0, y=0.0, z=2.6), up=dict(x=0, y=1, z=0), center=_CENTER),
                     aspectmode="data", aspectratio=None),
}

# ---------------------------------------------------------------------------
# 야구장 지오메트리 (단위 m, 지면 z=0)
#   홈플레이트 앞변(투수 대면, 폭 0.43m)을 y=HP_FRONT 에 둔다.
#   뒤 꼭지점(90도)은 포수 쪽(+y). 규정 깊이 0.43m.
# ---------------------------------------------------------------------------
HP_FRONT = FLIGHT_DISTANCE          # 홈플레이트 앞변 = 궤적 도달 지점(16.7m)
HP_CENTER_Y = HP_FRONT + 0.215      # 홈플레이트 중심 y (배터박스 기준점)


def _mesh_polygon(xs, ys, zs, color, opacity):
    """평면/단순 다각형을 fan triangulation 으로 채운 Mesh3d."""
    n = len(xs)
    return go.Mesh3d(
        x=xs, y=ys, z=zs,
        i=[0] * (n - 2), j=list(range(1, n - 1)), k=list(range(2, n)),
        color=color, opacity=opacity, flatshading=True,
        showlegend=False, hoverinfo="skip")


def _lines(xs, ys, zs, color, width=4):
    return go.Scatter3d(x=xs, y=ys, z=zs, mode="lines",
                        line=dict(color=color, width=width),
                        showlegend=False, hoverinfo="skip")


def field_traces():
    t = []
    # --- 지면 (옅은 녹색, 맥락용) ---
    t.append(_mesh_polygon([-2.2, 2.2, 2.2, -2.2],
                           [-4.5, -4.5, 20.0, 20.0],
                           [0, 0, 0, 0], "#cfe8cf", 0.30))

    # --- 홈플레이트 (오각형, 폭 0.43m, 뒤 꼭지점 +y) ---
    hx = [-0.216, 0.216, 0.216, 0.0, -0.216]
    hy = [HP_FRONT, HP_FRONT, HP_FRONT + 0.216, HP_FRONT + 0.43, HP_FRONT + 0.216]
    hz = [0.01] * 5
    t.append(_mesh_polygon(hx, hy, hz, "#ffffff", 1.0))
    t.append(_lines(hx + [hx[0]], hy + [hy[0]], hz + [hz[0]], "#777", 3))

    # --- 배터박스 2개 (1.22 x 1.83m, 중심선에서 0.15m, 흰 라인) ---
    for sgn in (+1, -1):                       # +x=한쪽 타석, -x=반대쪽
        x0, x1 = sgn * 0.15, sgn * (0.15 + 1.22)
        ya, yb = HP_CENTER_Y - 0.915, HP_CENTER_Y + 0.915   # 앞뒤 0.915m씩(총 1.83)
        t.append(_lines([x0, x1, x1, x0, x0],
                        [ya, ya, yb, yb, ya], [0.005] * 5, "#ffffff", 4))

    # --- 캐처박스 (1.09 x 2.44m, 홈플레이트 뒤) ---
    cy0 = HP_FRONT + 0.43
    t.append(_lines([-0.545, 0.545, 0.545, -0.545, -0.545],
                    [cy0, cy0, cy0 + 2.44, cy0 + 2.44, cy0], [0.005] * 5, "#ffffff", 4))

    # --- 스트라이크존 (수직면: 폭 0.43m, 높이 0.46~1.06m, 홈플레이트 앞변 평면) ---
    sx = [-0.216, 0.216, 0.216, -0.216]
    sz = [0.46, 0.46, 1.06, 1.06]
    t.append(_mesh_polygon(sx, [HP_FRONT] * 4, sz, "#ffd23f", 0.28))
    t.append(_lines(sx + [sx[0]], [HP_FRONT] * 5, sz + [sz[0]], "#e6a800", 4))

    # --- 투구 마운드 (둔덕: 중심 정상 z=0.25, 반지름 2.74m; 규정 18.44m 거리) ---
    rubber_y = HP_FRONT + 0.43 - 18.44         # 홈플레이트 뒤 꼭지점에서 60.5ft
    cy_m = rubber_y + 0.3
    th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    R = 2.74
    rim_x = R * np.cos(th)
    rim_y = cy_m + R * np.sin(th)
    nrim = len(th)
    mx = np.concatenate([[0.0], rim_x])
    my = np.concatenate([[cy_m], rim_y])
    mz = np.concatenate([[0.25], np.zeros(nrim)])
    t.append(go.Mesh3d(
        x=mx, y=my, z=mz,
        i=[0] * nrim, j=[1 + m for m in range(nrim)],
        k=[1 + (m + 1) % nrim for m in range(nrim)],
        color="#c19a6b", opacity=0.85, flatshading=True,
        showlegend=False, hoverinfo="skip"))
    # 투수판 (rubber, 폭 0.61m, 흰색)
    t.append(_mesh_polygon([-0.305, 0.305, 0.305, -0.305],
                           [rubber_y, rubber_y, rubber_y + 0.15, rubber_y + 0.15],
                           [0.255] * 4, "#ffffff", 1.0))
    return t


# ---------------------------------------------------------------------------
# 투수 자세(암 슬롯) — 릴리스 순간 정지 자세
#   theta: 어깨 기준 투구팔을 들어올린 각도[도] (수평=0, 수직=90, 언더=음수)
#   우투수 기준. 투구팔은 몸의 -x(글러브 반대) 쪽으로 뻗는다.
#   손끝(릴리스 포인트)이 곧 공 궤적의 출발점이 된다.
# ---------------------------------------------------------------------------
POSTURES = {
    "오버핸드":  85,
    "스리쿼터":  55,
    "사이드암":  12,
    "언더핸드": -22,
}
DEFAULT_POSTURE = "스리쿼터"

SH_THROW = np.array([-0.08, 0.0, 1.48])   # 투구팔 어깨 위치
ARM_LEN = 0.74                            # 어깨~손끝 길이[m]


def release_point(theta):
    """암 슬롯 각도 -> 릴리스 포인트(손끝) 좌표. y=0 평면."""
    th = np.radians(theta)
    return SH_THROW + ARM_LEN * np.array([-np.cos(th), 0.0, np.sin(th)])


def pitcher_visual(theta, rel, visible):
    """릴리스 순간 정지 자세의 투수를 단순 골격(stick figure)으로 표현.
    손끝은 정확히 rel(릴리스 포인트)에 위치한다."""
    sh_t = SH_THROW
    sh_g = np.array([0.32, 0.02, 1.44])               # 글러브팔 어깨
    neck = np.array([0.10, 0.00, 1.56])
    head = np.array([0.12, -0.02, 1.74])
    hip = np.array([0.10, 0.10, 0.95])
    elbow_t = sh_t + 0.5 * (rel - sh_t) + np.array([0.0, 0.06, 0.0])  # 투구팔 팔꿈치
    elbow_g = sh_g + np.array([0.10, 0.22, -0.18])    # 글러브팔
    hand_g = np.array([0.34, 0.40, 1.28])
    knee_f = np.array([0.12, 0.40, 0.55])             # 앞다리(홈쪽 착지)
    foot_f = np.array([0.14, 0.68, 0.06])
    knee_b = np.array([-0.04, -0.28, 0.55])           # 뒷다리(마운드 쪽)
    foot_b = np.array([-0.10, -0.62, 0.28])

    segs = [
        [hip, neck], [neck, head],                    # 척추~머리
        [sh_t, neck, sh_g],                           # 어깨선
        [sh_t, elbow_t, rel],                         # 투구팔 -> 손끝(릴리스)
        [sh_g, elbow_g, hand_g],                      # 글러브팔
        [hip, knee_f, foot_f], [hip, knee_b, foot_b], # 다리
    ]
    xs, ys, zs = [], [], []
    for seg in segs:
        for p in seg:
            xs.append(p[0]); ys.append(p[1]); zs.append(p[2])
        xs.append(None); ys.append(None); zs.append(None)

    skel = go.Scatter3d(x=xs, y=ys, z=zs, mode="lines",
                        line=dict(color="#1f3b8c", width=8),
                        visible=visible, showlegend=False, hoverinfo="skip")
    head_tr = go.Scatter3d(x=[head[0]], y=[head[1]], z=[head[2]], mode="markers",
                          marker=dict(size=13, color="#f0c8a0"),
                          visible=visible, showlegend=False, hoverinfo="skip")
    glove_tr = go.Scatter3d(x=[hand_g[0]], y=[hand_g[1]], z=[hand_g[2]], mode="markers",
                           marker=dict(size=11, color="#5a3a1a"),
                           visible=visible, showlegend=False, hoverinfo="skip")
    ball_tr = go.Scatter3d(x=[rel[0]], y=[rel[1]], z=[rel[2]], mode="markers",
                          marker=dict(size=6, color="white",
                                      line=dict(color="#cc0000", width=1)),
                          visible=visible, showlegend=False, hoverinfo="skip")
    return [skel, head_tr, glove_tr, ball_tr]


# --- figure 빌드: 야구장(고정) + 자세별 (투수 + 궤적) 블록 ---
fig2 = go.Figure()
_field = field_traces()
for tr in _field:
    fig2.add_trace(tr)
N_FIELD = len(_field)

posture_index = {}            # 자세명 -> (시작 trace 인덱스, 개수)
for pname, theta in POSTURES.items():
    rel = release_point(theta)
    res_p = run_all(release_pos=tuple(rel))     # 손끝에서 출발하는 궤적 재계산
    vis = (pname == DEFAULT_POSTURE)
    start = len(fig2.data)
    for tr in pitcher_visual(theta, rel, vis):
        fig2.add_trace(tr)
    for name, r in res_p.items():
        fig2.add_trace(go.Scatter3d(
            x=r["x"], y=r["y"], z=r["z"], mode="lines",
            line=dict(width=6, color=r["color"]), name=name, visible=vis,
            hovertemplate=f"<b>{name}</b><br>x=%{{x:.2f}} y=%{{y:.2f}} z=%{{z:.2f}}<extra></extra>"))
        fig2.add_trace(go.Scatter3d(
            x=[r["x"][-1]], y=[r["y"][-1]], z=[r["z"][-1]], mode="markers",
            marker=dict(size=4, color=r["color"]),
            showlegend=False, visible=vis, hoverinfo="skip"))
    posture_index[pname] = (start, len(fig2.data) - start)
N_TOTAL = len(fig2.data)


def posture_visible(pname):
    """자세 버튼용 visible 배열: 야구장은 항상, 선택 자세 블록만 표시."""
    v = [False] * N_TOTAL
    for i in range(N_FIELD):
        v[i] = True
    s, c = posture_index[pname]
    for i in range(s, s + c):
        v[i] = True
    return v
def _scene_args(v):
    """버튼 relayout용: 카메라 + 축 비율을 함께 적용."""
    a = {"scene.camera": v["camera"], "scene.aspectmode": v["aspectmode"]}
    if v["aspectratio"] is not None:
        a["scene.aspectratio"] = v["aspectratio"]
    return a


_DEFAULT = VIEWS["포수 시점"]
fig2.update_layout(
    title="야구 구질 3D 궤적 (버튼으로 시점 전환, 우투수 기준)",
    scene=dict(xaxis_title="x 좌우 [m]", yaxis_title="y 투수→포수 [m]",
               zaxis_title="z 상하 [m]",
               aspectmode=_DEFAULT["aspectmode"],
               aspectratio=_DEFAULT["aspectratio"],
               dragmode="turntable",                 # 드래그해도 화면이 눕지 않음(상하 고정)
               camera=_DEFAULT["camera"]),            # 기본을 포수 시점으로
    legend=dict(x=0, y=1), autosize=True, margin=dict(l=0, r=0, t=70, b=0),
    updatemenus=[
        dict(   # 시점 전환 (카메라)
            type="buttons", direction="right", showactive=True,
            x=0.5, y=1.02, xanchor="center", yanchor="bottom", pad=dict(t=2, b=2),
            buttons=[dict(label=name, method="relayout", args=[_scene_args(v)])
                     for name, v in VIEWS.items()]),
        dict(   # 투수 자세(암 슬롯) 전환
            type="buttons", direction="right", showactive=True,
            x=0.5, y=1.09, xanchor="center", yanchor="bottom", pad=dict(t=2, b=2),
            buttons=[dict(label=name, method="update",
                          args=[{"visible": posture_visible(name)}])
                     for name in POSTURES]),
    ])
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
