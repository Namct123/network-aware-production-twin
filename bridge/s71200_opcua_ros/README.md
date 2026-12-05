# MuJoCo ↔ ROS 2 ↔ S7-1200 OPC UA bridge

This folder is a **prepared interface**, not a verified PLC-to-MuJoCo six-slot simulation. The previous TIA backup was inspected and contained no CPU or program block. A new [S7-1200 V21 project archive](../../plc/Factory_Ladder_S71200/Factory_Ladder_S71200.zap21) was created; its FB1/DB1/OB1 compile with 0 errors and 0 warnings. The six-slot MuJoCo ROS I/O is still absent.

## Integration contract

The future MuJoCo ROS node must publish a JSON object with all keys from `sim_to_plc` **except `BridgeHeartbeat` and `SimAlive`** on `/twin/state` (`std_msgs/String`) at least 10 times per second, and subscribe to `/twin/command` (`std_msgs/String`) with all keys from `plc_to_sim`. The OPC UA bridge reads PLC command tags and writes simulated sensor tags. It does not move MuJoCo bodies itself. On stale `/twin/state`, it stops conveyor, pusher and emitter commands, preserves the vacuum command for a suspended load, and writes `SimAlive=FALSE`. The MuJoCo node must implement the request/ack and motion sequence handshakes.

In TIA Portal, expose the required members of `DB_Factory_Ladder` through the S7-1200 OPC UA server interface. Fill `twin_contract.json` with the actual PLC endpoint and **actual** node IDs shown by an OPC UA browser. Do not guess node IDs. The configured CPU order number and firmware must match the real hardware. On a physical S7-1200, OPC UA support requires suitable firmware and runtime licensing. Standard S7-PLCSIM for the ordinary S7-1200 does not provide OPC UA; this bridge cannot be tested end to end against that simulator alone.

Install the client library inside the ROS 2 Python environment when ready: `python -m pip install asyncua`. Then run `python opcua_ros_bridge.py --check` to validate that all node IDs have been filled, followed by `python opcua_ros_bridge.py --config twin_contract.json`. The MuJoCo model and PLC must run separately.

`LAD_NETWORKS.md` records the implemented FB steps, the verified compile result and the remaining integration work. Compile success does not demonstrate six-box acceptance. The next integration task is to extend the MuJoCo ROS node with the exact inputs above, verify its actuators and sensors, and run the full PLC-controlled cycle.
