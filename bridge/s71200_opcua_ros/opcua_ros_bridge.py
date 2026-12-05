"""Bridge an S7-1200 OPC UA server to a MuJoCo ROS 2 node.

ROS topics:
  /twin/command  std_msgs/String, JSON object of PLC commands
  /twin/state    std_msgs/String, JSON object of simulated sensors

The bridge deliberately refuses to start with unresolved OPC UA node IDs.
The MuJoCo model must implement the two topics and the request/ack handshakes.
"""

import argparse
import json
import math
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class RosEndpoint(Node):
    def __init__(self):
        super().__init__("s71200_mujoco_opcua_bridge")
        self.state = None
        self.state_time = 0.0
        self.publisher = self.create_publisher(String, "/twin/command", 10)
        self.create_subscription(String, "/twin/state", self.on_state, 10)

    def on_state(self, message):
        try:
            value = json.loads(message.data)
            if isinstance(value, dict):
                self.state = value
                self.state_time = time.monotonic()
        except json.JSONDecodeError:
            self.get_logger().warning("Ignoring invalid /twin/state JSON")


def validated_config(path):
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if "PLC_IP" in config["opcua_url"]:
        raise ValueError("Set the actual PLC OPC UA URL in twin_contract.json")
    for direction in ("plc_to_sim", "sim_to_plc"):
        for name, item in config[direction].items():
            if not item.get("node_id"):
                raise ValueError(f"Missing OPC UA node_id: {direction}.{name}")
    return config


def checked(value, kind, name):
    if kind == "bool":
        if type(value) is not bool:
            raise ValueError(f"{name} must be bool")
        return value
    if kind == "float":
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")
        return float(value)
    if kind == "int":
        if type(value) is not int or not -(2**31) <= value < 2**31:
            raise ValueError(f"{name} must be a signed 32-bit integer")
        return value
    raise ValueError(f"Unknown type for {name}: {kind}")


def run(config):
    from asyncua import ua
    from asyncua.sync import Client

    rclpy.init()
    ros = RosEndpoint()
    period = float(config["cycle_seconds"])
    try:
        with Client(config["opcua_url"], timeout=3) as client:
            commands = {name: client.get_node(item["node_id"]) for name, item in config["plc_to_sim"].items()}
            sensors = {name: client.get_node(item["node_id"]) for name, item in config["sim_to_plc"].items()}
            heartbeat = False
            while rclpy.ok():
                start = time.monotonic()
                rclpy.spin_once(ros, timeout_sec=0)
                payload = {
                    name: checked(commands[name].read_value(), item["type"], name)
                    for name, item in config["plc_to_sim"].items()
                }
                # A stale model must not receive motion commands.
                fresh = ros.state is not None and start - ros.state_time < 0.5
                if not fresh:
                    # Keep a held load attached; dropping vacuum on telemetry
                    # loss can release it over the machine. Stop movement.
                    for name in ("RunEnable", "EmitRequest", "MainConveyor", "TransferConveyor", "PusherExtend"):
                        payload[name] = False
                message = String()
                message.data = json.dumps(payload, separators=(",", ":"))
                ros.publisher.publish(message)
                if fresh:
                    # All required sensor values must exist; never fabricate occupancy.
                    state = ros.state
                    for name, item in config["sim_to_plc"].items():
                        if name in ("BridgeHeartbeat", "SimAlive"):
                            continue
                        value = checked(state[name], item["type"], name)
                        variant_type = {"bool": ua.VariantType.Boolean,
                                        "float": ua.VariantType.Float,
                                        "int": ua.VariantType.Int32}[item["type"]]
                        sensors[name].write_value(value, variant_type)
                sensors["SimAlive"].write_value(fresh, ua.VariantType.Boolean)
                heartbeat = not heartbeat
                sensors["BridgeHeartbeat"].write_value(heartbeat, ua.VariantType.Boolean)
                rclpy.spin_once(ros, timeout_sec=0)
                time.sleep(max(0.0, period - (time.monotonic() - start)))
    finally:
        ros.destroy_node()
        rclpy.shutdown()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(Path(__file__).with_name("twin_contract.json")))
    parser.add_argument("--check", action="store_true", help="Validate the config without connecting")
    args = parser.parse_args()
    config = validated_config(args.config)
    if args.check:
        print("Configuration complete")
    else:
        run(config)


if __name__ == "__main__":
    main()
