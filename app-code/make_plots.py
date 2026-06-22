"""구질 궤적 시각화: matplotlib 정적 3패널 PNG + plotly 인터랙티브 HTML"""
import os
import shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa
from pittch_line import run_all, run_all_aimed, FLIGHT_DISTANCE, PITCHES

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
_html_path = os.path.join(OUTPUT_DIR, "pittch-line-v010-realtime-aim-rpm.html")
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

# 고정 축 범위와 그 실제 길이 비율 (모든 시점·자세·손잡이에서 불변)
_XR, _YR, _ZR = [-2.9, 2.9], [-4.7, 20.2], [0.0, 2.45]
_AR = dict(x=(_XR[1] - _XR[0]), y=(_YR[1] - _YR[0]), z=(_ZR[1] - _ZR[0]))

# 각 시점: 카메라만 다르고, 박스 비율은 aspectmode='manual'+고정 aspectratio로 못박는다.
#  -> 데이터 분포(자세/손잡이)와 무관하게 화각·스케일이 전혀 변하지 않음. 비율은 실제값이라 왜곡 없음.
VIEWS = {
    "포수 시점":    dict(camera=dict(eye=dict(x=0.0, y=1.9, z=0.25), up=_UP_Z, center=_CENTER),
                     aspectmode="manual", aspectratio=_AR),
    "투수 뒤 시점": dict(camera=dict(eye=dict(x=0.0, y=-1.9, z=0.25), up=_UP_Z, center=_CENTER),
                     aspectmode="manual", aspectratio=_AR),
    "1루 측면":    dict(camera=dict(eye=dict(x=2.4, y=0.0, z=0.30), up=_UP_Z, center=_CENTER),
                     aspectmode="manual", aspectratio=_AR),
    "위에서":      dict(camera=dict(eye=dict(x=0.0, y=0.0, z=2.6), up=dict(x=0, y=1, z=0), center=_CENTER),
                     aspectmode="manual", aspectratio=_AR),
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


def _joints(theta):
    """역동적 릴리스 순간 관절 좌표. 투구팔(손끝)만 theta 의존, 그 외 자세는 고정.
    상체를 홈쪽으로 숙이고 다리를 크게 벌린 투구 순간 포즈."""
    rel = release_point(theta)
    sh_t = SH_THROW                                   # 투구 어깨(높음 -> 어깨 기울기)
    return dict(
        rel=rel, sh_t=sh_t,
        sh_g=np.array([0.30, 0.06, 1.34]),            # 글러브 어깨(낮음)
        neck=np.array([0.06, 0.10, 1.52]),            # 목(홈쪽 앞으로)
        head=np.array([0.04, 0.21, 1.72]),            # 머리(홈쪽으로 숙임)
        pelvis=np.array([0.08, -0.05, 1.00]),
        hip_t=np.array([-0.02, -0.05, 0.97]),         # 축발쪽 골반
        hip_g=np.array([0.18, -0.02, 0.99]),
        elbow_t=sh_t + 0.5 * (rel - sh_t) + np.array([0.0, 0.05, 0.0]),
        hand_t=rel,
        elbow_g=np.array([0.34, 0.30, 1.24]),         # 글러브 팔꿈치(가슴 앞)
        hand_g=np.array([0.16, 0.34, 1.02]),          # 글러브(몸 앞으로 당김)
        knee_f=np.array([0.22, 0.52, 0.52]),          # 앞다리 무릎(굽힘)
        foot_f=np.array([0.26, 0.88, 0.02]),          # 앞발(홈쪽 멀리 착지)
        knee_b=np.array([-0.16, -0.12, 0.66]),        # 뒷다리(거의 폄)
        foot_b=np.array([-0.24, -0.52, 0.40]),        # 뒷발(발끝, 들림 — 마운드 푸시)
    )


def _cyl(p0, p1, r0, r1, sides=6):
    """두 점을 잇는 저폴리곤 각기둥(taper 가능)의 (정점, 면) 반환."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    ax = p1 - p0
    L = np.linalg.norm(ax)
    ax = ax / L if L > 1e-9 else np.array([0.0, 0.0, 1.0])
    ref = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(ax, ref); u /= np.linalg.norm(u)
    v = np.cross(ax, u)
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring0 = [p0 + r0 * (np.cos(a) * u + np.sin(a) * v) for a in ang]
    ring1 = [p1 + r1 * (np.cos(a) * u + np.sin(a) * v) for a in ang]
    verts = ring0 + ring1 + [p0, p1]                  # 마지막 2개 = 캡 중심
    n = sides
    faces = []
    for s in range(n):
        s2 = (s + 1) % n
        faces.append((s, s2, n + s2))
        faces.append((s, n + s2, n + s))
        faces.append((2 * n, s2, s))                  # 바닥 캡
        faces.append((2 * n + 1, n + s, n + s2))      # 윗 캡
    return verts, faces


def pitcher_mesh(theta, visible, x_sign=1):
    """릴리스 순간 정지 자세를 저폴리곤 금속 인체(듀랄 스타일)로 표현.
    x_sign=+1: 원본(좌투), -1: x축 거울 반전(우투). 손끝이 궤적 출발점."""
    J = _joints(theta)
    V, F = [], []

    def add(verts, faces):
        off = len(V)
        V.extend(verts)
        F.extend((a + off, b + off, c + off) for (a, b, c) in faces)

    hc = J["head"]
    add(*_cyl(J["pelvis"], J["neck"], 0.15, 0.135, 6))                  # 몸통
    add(*_cyl(J["neck"], hc + np.array([0, 0, -0.09]), 0.06, 0.07, 5))  # 목
    add(*_cyl(J["sh_t"], J["sh_g"], 0.075, 0.075, 5))                   # 어깨선
    add(*_cyl(J["hip_t"], J["hip_g"], 0.095, 0.095, 5))                 # 골반
    add(*_cyl(hc + np.array([0, 0, -0.10]), hc + np.array([0, 0, 0.10]),
              0.10, 0.085, 6))                                          # 머리
    add(*_cyl(J["sh_t"], J["elbow_t"], 0.055, 0.05, 5))                 # 투구 상완
    add(*_cyl(J["elbow_t"], J["hand_t"], 0.05, 0.038, 5))               # 투구 전완
    add(*_cyl(J["sh_g"], J["elbow_g"], 0.055, 0.05, 5))                 # 글러브 상완
    add(*_cyl(J["elbow_g"], J["hand_g"], 0.05, 0.04, 5))               # 글러브 전완
    add(*_cyl(J["hip_t"], J["knee_f"], 0.085, 0.07, 5))                # 앞 대퇴
    add(*_cyl(J["knee_f"], J["foot_f"], 0.065, 0.045, 5))              # 앞 정강이
    add(*_cyl(J["hip_g"], J["knee_b"], 0.085, 0.07, 5))                # 뒤 대퇴
    add(*_cyl(J["knee_b"], J["foot_b"], 0.065, 0.045, 5))              # 뒤 정강이

    mesh = go.Mesh3d(
        x=[x_sign * p[0] for p in V], y=[p[1] for p in V], z=[p[2] for p in V],
        i=[f[0] for f in F], j=[f[1] for f in F], k=[f[2] for f in F],
        color="#cdd2d8", flatshading=True,                       # 크롬 실버
        lighting=dict(ambient=0.30, diffuse=0.55, specular=1.0,
                      roughness=0.08, fresnel=0.9),               # 강한 금속 반사
        lightposition=dict(x=120, y=-200, z=320),
        visible=visible, showlegend=False, hoverinfo="skip", name="pitcher")
    ball = go.Scatter3d(
        x=[x_sign * J["hand_t"][0]], y=[J["hand_t"][1]], z=[J["hand_t"][2]],
        mode="markers", marker=dict(size=6, color="white",
                                    line=dict(color="#cc0000", width=1)),
        visible=visible, showlegend=False, hoverinfo="skip")
    return [mesh, ball]


# ---------------------------------------------------------------------------
# 타자 (LG 트윈스 홈 유니폼 느낌: 흰 유니폼 + 레드 모자/포인트)
#   스윙 임팩트 자세 — 배트가 투구 라인(y)에 직각(x축 방향)으로 나간 순간
#   side=+1: 좌타(+x, 1루 쪽 타석), side=-1: 우타(-x, 3루 쪽 타석; x미러)
# ---------------------------------------------------------------------------
BAT_BOX_X = 0.72        # 타석 중심 x
BAT_Y = 16.9            # 타석 y (홈플레이트 근처)
_UNI, _RED, _BAT, _SKIN = "#f2f2f2", "#c4172c", "#9c6b3f", "#e9c9a8"


def _batter_parts():
    """좌타 기준 로컬 부위 목록: (p0, p1, r0, r1, sides, color).
    역동적 스윙 자세 — 다리는 넓게 벌려 앞다리를 뻗어 디디고 뒷다리는 차며,
    몸통은 숙이고 회전. 팔·배트는 직각(투구 라인 수직)을 유지."""
    sh_l = np.array([-0.22, 0.03, 1.32]); sh_r = np.array([0.14, -0.02, 1.36])  # 어깨 회전
    neck = np.array([-0.06, 0.04, 1.36]); head = np.array([-0.10, 0.05, 1.54])  # 숙임+기울임
    pelvis = np.array([0.0, 0.0, 0.86])
    hip_l = np.array([-0.10, 0.0, 0.84]); hip_r = np.array([0.10, 0.0, 0.86])
    hand = np.array([-0.18, 0.02, 1.06])             # 모은 양손(그립) — 유지
    el_l = np.array([-0.32, 0.0, 1.16]); el_r = np.array([0.0, 0.05, 1.10])     # 유지
    bat_end = np.array([-1.20, 0.03, 1.14])          # 배트 끝 (직각 = -x) — 유지
    knee_l = np.array([-0.32, 0.0, 0.44]); foot_l = np.array([-0.54, 0.04, 0.0])  # 앞다리(뻗어 디딤)
    knee_r = np.array([0.36, 0.10, 0.52]); foot_r = np.array([0.56, 0.18, 0.12])  # 뒷다리(굽혀 차기)
    P = []
    def seg(a, b, r0, r1, c, s=5): P.append((a, b, r0, r1, s, c))
    seg(pelvis, neck, 0.15, 0.13, _UNI, 6)                          # 몸통
    seg(neck, head + np.array([0, 0, -0.06]), 0.055, 0.06, _SKIN, 5)  # 목
    seg(head + np.array([0, 0, -0.08]), head + np.array([0, 0, 0.09]),
        0.095, 0.085, _RED, 6)                                       # 머리(모자=레드)
    seg(sh_l, sh_r, 0.07, 0.07, _UNI, 5)                            # 어깨
    seg(hip_l, hip_r, 0.09, 0.09, _UNI, 5)                          # 골반
    seg(sh_l, el_l, 0.05, 0.045, _UNI, 5); seg(el_l, hand, 0.045, 0.038, _SKIN, 5)
    seg(sh_r, el_r, 0.05, 0.045, _UNI, 5); seg(el_r, hand, 0.045, 0.038, _SKIN, 5)
    seg(hand, bat_end, 0.028, 0.022, _BAT, 6)                       # 배트(직각)
    seg(hip_l, knee_l, 0.08, 0.065, _UNI, 5); seg(knee_l, foot_l, 0.06, 0.045, _UNI, 5)
    seg(hip_r, knee_r, 0.08, 0.065, _UNI, 5); seg(knee_r, foot_r, 0.06, 0.045, _UNI, 5)
    return P


def batter_mesh(side, visible):
    """타자 Mesh3d 와 기본 월드 정점(JS 키·위치 변환용)을 반환."""
    cx = side * BAT_BOX_X
    V, F, FC = [], [], []
    for (a, b, r0, r1, s, c) in _batter_parts():
        verts, faces = _cyl(a, b, r0, r1, s)
        off = len(V)
        V.extend(verts)
        for f in faces:
            F.append((f[0] + off, f[1] + off, f[2] + off))
            FC.append(c)
    X = [side * p[0] + cx for p in V]      # 우타는 x미러
    Y = [p[1] + BAT_Y for p in V]
    Z = [p[2] for p in V]
    mesh = go.Mesh3d(
        x=X, y=Y, z=Z,
        i=[f[0] for f in F], j=[f[1] for f in F], k=[f[2] for f in F],
        facecolor=FC, flatshading=True,
        lighting=dict(ambient=0.55, diffuse=0.7, specular=0.25, roughness=0.6),
        visible=visible, showlegend=False, hoverinfo="skip", name="batter")
    return mesh, [X, Y, Z]
    return mesh, [X, Y, Z]

HANDS = [("좌투수", +1), ("우투수", -1)]
DEFAULT_HAND = "좌투수"

fig2 = go.Figure()
_field = field_traces()
for tr in _field:
    fig2.add_trace(tr)
N_FIELD = len(_field)

# 투수: 손×자세 블록 (메시 + 공 마커). visible 토글
block_index = {}
for hand_label, s in HANDS:
    for pname, theta in POSTURES.items():
        start = len(fig2.data)
        for tr in pitcher_mesh(theta, False, x_sign=s):
            fig2.add_trace(tr)
        block_index[f"{hand_label}|{pname}"] = [start, len(fig2.data) - start]

# 궤적 튜브 + 끝점 공 placeholder (JS가 실시간 적분해 채움)
_pitch_list, traj_idx, end_idx = [], [], []
for name, p in PITCHES.items():
    _pitch_list.append(dict(name=name, speed=p["speed"], spin=p["spin"],
                            axis=list(p["axis"]), color=p["color"]))
    traj_idx.append(len(fig2.data))
    fig2.add_trace(go.Mesh3d(x=[], y=[], z=[], i=[], j=[], k=[], color=p["color"],
        flatshading=False, lighting=dict(ambient=0.5, diffuse=0.8, specular=0.3, roughness=0.4),
        visible=True, showlegend=False, hoverinfo="skip", name=name))
    end_idx.append(len(fig2.data))
    fig2.add_trace(go.Mesh3d(x=[], y=[], z=[], i=[], j=[], k=[], color=p["color"],
        flatshading=True, visible=True, showlegend=False, hoverinfo="skip"))

# 범례용 dummy (구질 색·이름)
for name, p in PITCHES.items():
    fig2.add_trace(go.Scatter3d(x=[None], y=[None], z=[None], mode="lines",
        line=dict(color=p["color"], width=6), name=name,
        showlegend=True, visible=True, hoverinfo="skip"))

# 타자
bat_left = len(fig2.data); _m, _bl = batter_mesh(+1, False); fig2.add_trace(_m)
bat_right = len(fig2.data); _m, _br = batter_mesh(-1, False); fig2.add_trace(_m)
N_TOTAL = len(fig2.data)

_def = block_index[f"{DEFAULT_HAND}|{DEFAULT_POSTURE}"]
for i in range(_def[0], _def[0] + _def[1]):
    fig2.data[i].visible = True


def _scene_args(v):
    a = {"scene.camera": v["camera"], "scene.aspectmode": v["aspectmode"]}
    if v["aspectratio"] is not None:
        a["scene.aspectratio"] = v["aspectratio"]
    return a


_DEFAULT = VIEWS["포수 시점"]
fig2.update_layout(scene=dict(
    xaxis=dict(title="x 좌우 [m]", range=_XR),
    yaxis=dict(title="y 투수→포수 [m]", range=_YR),
    zaxis=dict(title="z 상하 [m]", range=_ZR),
    aspectmode=_DEFAULT["aspectmode"], aspectratio=_DEFAULT["aspectratio"],
    dragmode="turntable", camera=_DEFAULT["camera"]),
    legend=dict(x=0, y=1, bgcolor="rgba(255,255,255,0.6)"),
    margin=dict(l=0, r=0, t=0, b=0), autosize=True)

import json
_plot_div = fig2.to_html(include_plotlyjs="cdn", full_html=False, div_id="plot",
                         default_width="100%", default_height="100%", config={"responsive": True})
_meta = dict(N_FIELD=N_FIELD, N_TOTAL=N_TOTAL, blocks=block_index,
    hands=[h for h, _ in HANDS], postures=list(POSTURES.keys()),
    views={n: _scene_args(v) for n, v in VIEWS.items()},
    pitches=_pitch_list, release={pn: list(release_point(th)) for pn, th in POSTURES.items()},
    trajIdx=traj_idx, endIdx=end_idx, FD=FLIGHT_DISTANCE,
    batLeft=bat_left, batRight=bat_right, baseLeft=_bl, baseRight=_br,
    defHand=DEFAULT_HAND, defPosture=DEFAULT_POSTURE, defView="포수 시점")

with open("_page_template.html", encoding="utf-8") as f:
    _PAGE = f.read()
html = _PAGE.replace("__META__", json.dumps(_meta, ensure_ascii=False)).replace("__PLOT__", _plot_div)
with open(_html_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"saved {_html_path}")
_index_path = os.path.join(OUTPUT_DIR, "index.html")
shutil.copyfile(_html_path, _index_path)
print(f"saved {_index_path}")
