from __future__ import annotations

import ast
import math
import operator
from typing import Any

SAFE_BINARY_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

SAFE_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

SAFE_FUNCTIONS: dict[str, Any] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "pow": math.pow,
    "degrees": math.degrees,
    "radians": math.radians,
}

SAFE_CONSTANTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

ENGINEERING_REFERENCES: dict[str, dict[str, Any]] = {
    "STM32F4": {
        "name": "STM32F4 Series Microcontroller",
        "category": "Microcontroller",
        "aliases": ["stm32", "stm32f407", "stm32f401", "stm32f411", "cortex-m4"],
        "specs": {
            "core": "ARM Cortex-M4F (with FPU and DSP instructions)",
            "max_clock": "84 MHz to 180 MHz (e.g., STM32F407: 168 MHz)",
            "flash": "Up to 2 MB",
            "sram": "Up to 384 KB",
            "operating_voltage": "1.7 V to 3.6 V (nominal 3.3 V)",
            "peripherals": "ADC (12-bit), DAC, SPI, I2C, USART, CAN, USB OTG, Timers/PWM",
        },
        "notes": "Commonly used for real-time control, motor drives, DSP, and industrial embedded systems.",
    },
    "ESP32": {
        "name": "ESP32 SoC",
        "category": "Wireless Microcontroller",
        "aliases": ["esp-32", "esp32-wroom", "esp32-devkit", "espressif"],
        "specs": {
            "core": "Dual-core Xtensa LX6 (up to 240 MHz)",
            "wireless": "2.4 GHz Wi-Fi (802.11 b/g/n) + Bluetooth v4.2 BR/EDR and BLE",
            "sram": "520 KB internal SRAM",
            "operating_voltage": "2.3 V to 3.6 V (nominal 3.3 V; dev boards accept 5 V via regulator)",
            "adc": "12-bit SAR ADC (up to 18 channels)",
            "interfaces": "SPI, I2C, UART, I2S, CAN (TWAI), PWM, capacitive touch",
        },
        "notes": "Popular for IoT nodes, wireless sensor telemetry, and edge prototyping.",
    },
    "LM7805": {
        "name": "LM7805 Linear Voltage Regulator",
        "category": "Power Management IC",
        "aliases": ["7805", "l7805", "lm7805ct", "5v regulator"],
        "specs": {
            "output_voltage": "5.0 V fixed (typical ±4% tolerance)",
            "input_voltage": "7.5 V to 35 V DC (min ~2 V–2.5 V dropout overhead)",
            "max_output_current": "Up to 1.0 A – 1.5 A with adequate heatsinking",
            "package": "TO-220 (common), TO-263",
            "protection": "Internal thermal overload and short-circuit current limiting",
            "power_dissipation": "P_diss = (Vin - Vout) * Iout",
        },
        "notes": "Add decoupling capacitors (typically 0.33 uF input, 0.1 uF output) close to the pins.",
    },
    "MPU6050": {
        "name": "MPU-6050 6-Axis IMU",
        "category": "Sensor",
        "aliases": ["mpu-6050", "imu", "6-axis imu", "gy-521"],
        "specs": {
            "sensors": "3-axis MEMS gyroscope + 3-axis MEMS accelerometer + temperature sensor",
            "interface": "I2C (default address 0x68, alternate 0x69 when AD0 is high)",
            "supply_voltage": "2.375 V to 3.46 V (GY-521 breakout includes regulator for 3.3 V–5 V)",
            "gyro_ranges": "±250, ±500, ±1000, ±2000 deg/s",
            "accel_ranges": "±2g, ±4g, ±8g, ±16g",
            "adc_resolution": "16-bit for each channel",
        },
        "notes": "Includes an onboard Digital Motion Processor (DMP) for sensor fusion and orientation estimates.",
    },
    "Zener Diode": {
        "name": "Zener Diode",
        "category": "Semiconductor Component",
        "aliases": ["zener", "voltage reference diode", "breakdown diode"],
        "specs": {
            "operation": "Operates in reverse breakdown region to maintain a nearly constant voltage (Vz)",
            "typical_vz_range": "2.4 V to 200 V",
            "series_resistor_formula": "R_s = (Vin - Vz) / (Iz_min + Iload_max)",
            "power_rating": "P_z = Vz * Iz (common ratings: 0.25 W, 0.5 W, 1 W, 5 W)",
            "applications": "Shunt voltage regulation, voltage clamping, surge/overvoltage protection",
        },
        "notes": "Forward-biased behavior is similar to a standard silicon diode (~0.7 V drop).",
    },
    "Parallel Resonance": {
        "name": "Parallel RLC Resonance",
        "category": "Circuit Theory",
        "aliases": ["parallel rlc", "tank circuit", "anti-resonance", "lc tank"],
        "specs": {
            "resonant_frequency": "f0 = 1 / (2 * pi * sqrt(L * C))",
            "angular_frequency": "omega0 = 1 / sqrt(L * C)",
            "impedance_at_resonance": "Maximum (for ideal LC, approaches infinity; with parallel R, equals R)",
            "quality_factor": "Q = R * sqrt(C / L) = R / (omega0 * L) = omega0 * R * C",
            "bandwidth": "BW = f0 / Q = 1 / (2 * pi * R * C)",
            "current_behavior": "Line current is minimum at resonance while circulating branch currents peak",
        },
        "notes": "Used in RF tuned amplifiers, bandpass filters, and oscillators.",
    },
}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        raise ValueError(f"Unsupported constant: {node.value!r}")
    if isinstance(node, ast.Name):
        if node.id in SAFE_CONSTANTS:
            return SAFE_CONSTANTS[node.id]
        raise ValueError(f"Unknown identifier: '{node.id}'")
    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in SAFE_BINARY_OPS:
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if op_type is ast.Pow and abs(right) > 1000:
            raise ValueError("Exponent magnitude too large.")
        return float(SAFE_BINARY_OPS[op_type](left, right))
    if isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in SAFE_UNARY_OPS:
            raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
        return float(SAFE_UNARY_OPS[op_type](_eval_node(node.operand)))
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in SAFE_FUNCTIONS:
            raise ValueError("Only approved math functions are allowed.")
        if node.keywords:
            raise ValueError("Keyword arguments are not supported in math expressions.")
        args = [_eval_node(arg) for arg in node.args]
        return float(SAFE_FUNCTIONS[node.func.id](*args))
    raise ValueError(f"Unsupported syntax element: {type(node).__name__}")


def calculate_expression(expression: str) -> dict[str, Any]:
    """Safely evaluate a mathematical or engineering expression."""
    raw = (expression or "").strip()
    if not raw:
        return {"ok": False, "expression": raw, "error": "Expression is empty."}
    if len(raw) > 200:
        return {"ok": False, "expression": raw, "error": "Expression exceeds maximum length (200 chars)."}

    try:
        tree = ast.parse(raw, mode="eval")
        value = _eval_node(tree)
        if math.isnan(value) or math.isinf(value):
            return {"ok": False, "expression": raw, "error": "Result is not a finite number."}
        rounded = round(value, 6)
        return {
            "ok": True,
            "expression": raw,
            "result": rounded,
            "formatted": f"{rounded:g}",
        }
    except ZeroDivisionError:
        return {"ok": False, "expression": raw, "error": "Division by zero."}
    except Exception as exc:
        return {"ok": False, "expression": raw, "error": str(exc)}


def lookup_reference(term: str) -> dict[str, Any]:
    """Search the built-in engineering reference dictionary."""
    query = (term or "").strip().lower()
    if not query:
        return {
            "ok": False,
            "term": term,
            "error": "Search term is empty.",
            "available_entries": list(ENGINEERING_REFERENCES.keys()),
        }

    # Exact key or alias match first
    for key, entry in ENGINEERING_REFERENCES.items():
        if query == key.lower() or query in entry["aliases"]:
            return {"ok": True, "matched_key": key, "entry": entry}

    # Substring match across key, name, aliases, category, and notes
    matches: list[dict[str, Any]] = []
    for key, entry in ENGINEERING_REFERENCES.items():
        haystack = " ".join(
            [
                key,
                entry["name"],
                entry["category"],
                " ".join(entry["aliases"]),
                entry["notes"],
            ]
        ).lower()
        if query in haystack or any(token in haystack for token in query.split() if len(token) >= 3):
            matches.append({"matched_key": key, "entry": entry})

    if matches:
        return {"ok": True, "matches": matches}

    return {
        "ok": False,
        "term": term,
        "error": f"No reference found for '{term}'.",
        "available_entries": list(ENGINEERING_REFERENCES.keys()),
    }


TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "calculate_expression",
            "description": (
                "Safely evaluate a math expression for engineering/circuit calculations "
                "(supports +, -, *, /, **, parentheses, pi, e, sqrt, sin, cos, tan, log, log10, exp, pow, abs, round)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Python-style math expression, e.g. '1 / (2 * pi * sqrt(1e-3 * 1e-6))' or '(12 - 5) * 0.5'.",
                    }
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_reference",
            "description": (
                "Look up specifications for common engineering components and concepts "
                "(STM32F4, ESP32, LM7805, MPU6050, Zener Diode, Parallel Resonance)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "term": {
                        "type": "string",
                        "description": "Component name or engineering concept to look up, e.g. 'LM7805' or 'Parallel Resonance'.",
                    }
                },
                "required": ["term"],
            },
        },
    },
]


def execute_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "calculate_expression":
        return calculate_expression(str(arguments.get("expression", "")))
    if name == "lookup_reference":
        return lookup_reference(str(arguments.get("term", "")))
    return {"ok": False, "error": f"Unknown tool: '{name}'"}
