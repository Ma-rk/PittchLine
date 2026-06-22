"""
야구 구질(pitch) 3차원 궤적 시뮬레이션
========================================
강체 비행 물리(중력 + 항력 + 마그누스 힘)를 적분하여 각 구질의 궤적을 계산한다.

좌표계 (우투수 기준)
  +y : 투수 -> 포수 (피칭 진행 방향)
  +z : 위 (상하)
  +x : 포수 시점에서 오른쪽 (좌우)

회전 벡터 omega(rad/s)와 속도 v의 외적 omega x v 방향으로 마그누스 힘이 작용한다.
  - omega = +x (순수 backspin) -> 마그누스 +z (덜 떨어짐, rise)
  - omega = -x (topspin)       -> 마그누스 -z (급강하, drop)
  - omega = +y (gyro spin)     -> v와 평행하므로 마그누스 = 0 (휘지 않음)
"""

import numpy as np
from scipy.integrate import solve_ivp

# ---------------------------------------------------------------------------
# 물리 상수 (MLB 규격 야구공, 표준 대기)
# ---------------------------------------------------------------------------
M_BALL = 0.145          # 질량 [kg]
R_BALL = 0.0365         # 반지름 [m]  (지름 ~73mm)
A_BALL = np.pi * R_BALL**2   # 단면적 [m^2]
RHO_AIR = 1.225         # 공기 밀도 [kg/m^3]
G = 9.81                # 중력 가속도 [m/s^2]
CD = 0.33               # 항력 계수 (구속 영역에서 대략 일정)

MPH_TO_MS = 0.44704
RPM_TO_RADS = 2 * np.pi / 60

# release point 에서 홈플레이트 앞 타격지점까지의 비행 거리 [m]
FLIGHT_DISTANCE = 16.7
RELEASE_HEIGHT = 1.9    # 릴리스 높이 [m]


def lift_coeff(omega_perp_mag, v_mag):
    """spin factor 기반 양력(마그누스) 계수. Alan Nathan 의 경험식 근사.
    omega_perp_mag: 속도에 수직인 회전 성분의 크기 [rad/s]
    """
    S = R_BALL * omega_perp_mag / max(v_mag, 1e-6)   # spin factor
    return 0.62 * S**0.70


def _accel(v, omega):
    """현재 속도 v, 회전 omega 에 대한 가속도 벡터."""
    v_mag = np.linalg.norm(v)

    # 항력: 속도 반대 방향
    f_drag = -0.5 * RHO_AIR * CD * A_BALL * v_mag * v

    # 마그누스: 회전 중 '속도에 수직인 성분'만 기여 (gyro 성분 제거)
    v_hat = v / max(v_mag, 1e-9)
    omega_perp = omega - np.dot(omega, v_hat) * v_hat
    cross = np.cross(omega, v)
    cross_mag = np.linalg.norm(cross)
    if cross_mag > 1e-9:
        cl = lift_coeff(np.linalg.norm(omega_perp), v_mag)
        f_magnus = 0.5 * RHO_AIR * cl * A_BALL * v_mag**2 * (cross / cross_mag)
    else:
        f_magnus = np.zeros(3)

    return np.array([0.0, 0.0, -G]) + (f_drag + f_magnus) / M_BALL


def simulate(speed_mph, spin_rpm, spin_axis, launch_deg=-1.0, release_pos=None, v0_vec=None):
    """단일 구질 궤적을 적분한다.
    spin_axis: 회전축 방향 벡터(크기 무관, 내부에서 정규화). spin_rpm 이 실제 회전수.
    launch_deg: 릴리스 시 수평 대비 발사각(아래로 약간 던지면 음수). v0_vec 지정 시 무시.
    release_pos: 릴리스 포인트(공을 놓는 손끝 좌표) [x, y, z]. None이면 기본 높이.
    v0_vec: 초기 속도 벡터[m/s]를 직접 지정(조준용). None이면 launch_deg로 +y 방향 발사.
    반환: (T, X, Y, Z) 시계열
    """
    speed = speed_mph * MPH_TO_MS
    axis = np.asarray(spin_axis, dtype=float)
    axis /= np.linalg.norm(axis)
    omega = axis * (spin_rpm * RPM_TO_RADS)

    if v0_vec is not None:
        v0 = np.array(v0_vec, dtype=float)
    else:
        ang = np.radians(launch_deg)
        v0 = np.array([0.0, speed * np.cos(ang), speed * np.sin(ang)])
    if release_pos is None:
        release_pos = (0.0, 0.0, RELEASE_HEIGHT)
    r0 = np.array(release_pos, dtype=float)
    state0 = np.concatenate([r0, v0])

    def rhs(t, s):
        r, v = s[:3], s[3:]
        return np.concatenate([v, _accel(v, omega)])

    def reached_plate(t, s):
        return s[1] - FLIGHT_DISTANCE
    reached_plate.terminal = True
    reached_plate.direction = 1

    sol = solve_ivp(rhs, [0, 1.0], state0, events=reached_plate,
                    max_step=1e-3, rtol=1e-8, atol=1e-9, dense_output=True)
    return sol.t, sol.y[0], sol.y[1], sol.y[2]


# ---------------------------------------------------------------------------
# 구질 정의 (우투수 기준, 대표적 평균값. 실제 선수별로 편차가 큼)
#   speed: 구속[mph], spin: 총 회전수[rpm], axis: 회전축 방향 (x, y, z)
# ---------------------------------------------------------------------------
PITCHES = {
    "4-Seam Fastball": dict(speed=95, spin=2300, axis=( 0.0,  0.0,  1.0), color="#e6194b"),
    #  순수 backspin(+x축 회전). axis 의 z성분은 무시되도록... -> 아래에서 회전축을 직접 지정
}

# 회전축을 직관적으로 지정하기 위해, '회전축 벡터'를 좌표축 기준으로 명시한다.
#   backspin 회전축 = +x  (마그누스 +z, 위로)
#   topspin  회전축 = -x  (마그누스 -z, 아래로)
#   side(+z) 회전축      (마그누스 -x)
#   gyro 회전축 = +y     (마그누스 0)
PITCHES = {
    # name              speed  spin   회전축(x,y,z)           color
    "4-Seam Fastball": dict(speed=95, spin=2300, axis=( 0.95, 0.0,  0.30), color="#e6194b"),
    "2-Seam / Sinker": dict(speed=93, spin=2100, axis=( 0.55, 0.0,  0.83), color="#f58231"),
    "Cutter":          dict(speed=89, spin=2400, axis=( 0.80, 0.10,-0.45), color="#3cb44b"),
    "Slider":          dict(speed=85, spin=2400, axis=(-0.25, 0.70,-0.60), color="#4363d8"),
    "Curveball":       dict(speed=79, spin=2600, axis=(-0.90, 0.0, -0.35), color="#911eb4"),
    "Changeup":        dict(speed=84, spin=1700, axis=( 0.55, 0.10, 0.80), color="#42d4f4"),
    "Splitter":        dict(speed=85, spin=1100, axis=( 0.30, 0.0,  0.30), color="#a9a9a9"),
}


def run_all(release_pos=None):
    results = {}
    for name, p in PITCHES.items():
        t, x, y, z = simulate(p["speed"], p["spin"], p["axis"], release_pos=release_pos)
        results[name] = dict(t=t, x=x, y=y, z=z, **p)
    return results


# 스트라이크존 조준 목표: 좌우 중앙, 높이는 중력 낙하를 감안해 존 중심보다 약간 위
STRIKE_TARGET = (0.0, FLIGHT_DISTANCE, 0.95)


def run_all_aimed(release_pos, target=STRIKE_TARGET):
    """모든 구질을 '릴리스 포인트 -> 스트라이크존 중심' 직선 방향으로 발사한 궤적.
    초기 조준(영점)은 존 중심을 향하지만, 비행 중 구질별 마그누스·중력으로
    도착점은 존 주변에 산발한다. (도착점을 강제로 맞추는 역산이 아니라 방향만 조준)"""
    rel = np.array(release_pos, dtype=float)
    d = np.array(target, dtype=float) - rel
    d /= np.linalg.norm(d)
    results = {}
    for name, p in PITCHES.items():
        sp = p["speed"] * MPH_TO_MS
        t, x, y, z = simulate(p["speed"], p["spin"], p["axis"],
                              release_pos=release_pos, v0_vec=sp * d)
        results[name] = dict(t=t, x=x, y=y, z=z, **p)
    return results


if __name__ == "__main__":
    res = run_all()
    print(f"{'Pitch':<18}{'time(s)':>9}{'drop(cm)':>10}{'horiz(cm)':>11}")
    print("-" * 48)
    for name, r in res.items():
        drop = (r["z"][0] - r["z"][-1]) * 100          # 총 낙폭(중력+마그누스 합산)
        horiz = (r["x"][-1] - r["x"][0]) * 100          # 좌우 변화
        print(f"{name:<18}{r['t'][-1]:>9.3f}{drop:>10.1f}{horiz:>11.1f}")
