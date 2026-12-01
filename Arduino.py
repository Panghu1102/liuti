# 由 Panghu1102（Li Xinze）完成！
import math

from config import A_JET, ALPHA_DEG, ETA, K, RHO, V0, V1


def voltage_to_force(v: float, k: float, v0: float) -> float:
    return k * max(v - v0, 0.0)


def calc_v0(
    fx: float,
    v1: float,
    alpha_rad: float,
    a_jet: float,
    rho: float,
    eta: float,
) -> float:
    return fx / (eta * rho * a_jet * v1 * math.cos(alpha_rad) ** 2)

alpha_rad = math.radians(ALPHA_DEG)

# 真tm燃尽
def voltage_to_velocity(voltage: float) -> float:
    """Apply the original force and velocity calculations unchanged."""
    force = voltage_to_force(voltage, K, V0)
    return calc_v0(force, V1, alpha_rad, A_JET, RHO, ETA)


if __name__ == "__main__":
    from main import main

    main()