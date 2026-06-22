# ROS 2 + PyBullet Example

This is a small ROS 2 project I built while learning how **nodes, topics, services, and actions** work together.

The robot runs inside PyBullet and can be controlled in a few different ways:

* send velocity commands through a topic
* read the robot pose from another topic
* reset the robot using a service
* move the robot a fixed distance using an action
* run a separate publisher node with a predefined motion sequence

The project uses two ROS 2 packages:

```text
pybullet_robot_interfaces
pybullet_robot
```

`pybullet_robot_interfaces` contains the custom action definition, while `pybullet_robot` contains the simulator and ROS 2 nodes.

---

## What this example covers

### Node

The main node is:

```text
/pybullet_robot_node
```

It owns the PyBullet simulation and handles all ROS communication.

### Topics

The robot subscribes to:

```text
/robot/cmd_vel
```

Message type:

```text
geometry_msgs/msg/Twist
```

The robot publishes its pose on:

```text
/robot/pose
```

Message type:

```text
geometry_msgs/msg/PoseStamped
```

### Service

The robot can be reset using:

```text
/robot/reset
```

Service type:

```text
std_srvs/srv/Empty
```

### Action

The robot can move a requested distance using:

```text
/robot/move_distance
```

Custom action type:

```text
pybullet_robot_interfaces/action/MoveDistance
```

The action accepts:

```text
distance
speed
```

It sends feedback with:

```text
distance_traveled
distance_remaining
```

And returns:

```text
success
final_distance
message
```

---

## Project structure

```text
ros2-ex1/
├── src/
│   ├── pybullet_robot_interfaces/
│   │   ├── action/
│   │   │   └── MoveDistance.action
│   │   ├── CMakeLists.txt
│   │   └── package.xml
│   │
│   └── pybullet_robot/
│       ├── package.xml
│       ├── setup.py
│       ├── setup.cfg
│       ├── resource/
│       │   └── pybullet_robot
│       └── pybullet_robot/
│           ├── __init__.py
│           ├── simulator_node.py
│           ├── move_client.py
│           └── velocity_commander.py
```

---

## Requirements

This project was tested with:

* ROS 2 Lyrical
* Python 3.14
* PyBullet
* Ubuntu Linux

You will also need:

```bash
sudo apt install python3-colcon-common-extensions
```

---

## Python environment

I used a virtual environment created from the system Python so it stays compatible with the ROS 2 installation.

Create it with:

```bash
/usr/bin/python3 -m venv \
  ~/venvs/ros2-lyrical \
  --system-site-packages
```

Activate it:

```bash
source ~/venvs/ros2-lyrical/bin/activate
```

Install PyBullet:

```bash
python -m pip install pybullet
```

Check that both ROS 2 and PyBullet are available:

```bash
python -c "
import rclpy
import pybullet

print('rclpy OK')
print('PyBullet OK')
"
```

---

## Build

Go to the workspace:

```bash
cd ~/Desktop/ros2-ex1
```

Activate the environment:

```bash
source ~/venvs/ros2-lyrical/bin/activate
```

Source ROS 2:

```bash
source /opt/ros/lyrical/setup.bash
```

Build:

```bash
colcon build \
  --symlink-install \
  --cmake-args \
  -DPython3_EXECUTABLE="$VIRTUAL_ENV/bin/python3"
```

Source the workspace:

```bash
source install/setup.bash
```

---

## Run the simulator

```bash
ros2 run pybullet_robot simulator
```

A PyBullet window should open with a simple box-shaped robot.

---

## Check the node

In another terminal:

```bash
source ~/venvs/ros2-lyrical/bin/activate
source /opt/ros/lyrical/setup.bash
source ~/Desktop/ros2-ex1/install/setup.bash
```

List the nodes:

```bash
ros2 node list
```

Expected output:

```text
/pybullet_robot_node
```

Inspect the node:

```bash
ros2 node info /pybullet_robot_node
```

---

## Read the robot pose

```bash
ros2 topic echo /robot/pose
```

This prints the robot position and orientation from PyBullet.

---

## Move the robot with a topic

Move forward:

```bash
ros2 topic pub --rate 10 \
  /robot/cmd_vel \
  geometry_msgs/msg/Twist \
  "{linear: {x: 0.5}, angular: {z: 0.0}}"
```

Stop the publisher with `Ctrl+C`.

Then send a zero-velocity command:

```bash
ros2 topic pub --once \
  /robot/cmd_vel \
  geometry_msgs/msg/Twist \
  "{linear: {x: 0.0}, angular: {z: 0.0}}"
```

Turn the robot:

```bash
ros2 topic pub --rate 10 \
  /robot/cmd_vel \
  geometry_msgs/msg/Twist \
  "{linear: {x: 0.0}, angular: {z: 0.8}}"
```

Move in a curve:

```bash
ros2 topic pub --rate 10 \
  /robot/cmd_vel \
  geometry_msgs/msg/Twist \
  "{linear: {x: 0.4}, angular: {z: 0.5}}"
```

---

## Reset the robot

```bash
ros2 service call \
  /robot/reset \
  std_srvs/srv/Empty \
  "{}"
```

The robot should return to its starting position.

---

## Move a fixed distance with an action

```bash
ros2 action send_goal \
  /robot/move_distance \
  pybullet_robot_interfaces/action/MoveDistance \
  "{distance: 2.0, speed: 0.4}" \
  --feedback
```

You should see feedback like:

```text
distance_traveled
distance_remaining
```

At the end, the action returns a final result.

To move backward, use a negative distance:

```bash
ros2 action send_goal \
  /robot/move_distance \
  pybullet_robot_interfaces/action/MoveDistance \
  "{distance: -1.0, speed: 0.3}" \
  --feedback
```

---

## Run the Python action client

```bash
ros2 run pybullet_robot move_client -- 3.0 0.5
```

The arguments are:

```text
distance speed
```

For example:

```bash
ros2 run pybullet_robot move_client -- -2.0 0.4
```

---

## Run the predefined velocity sequence

```bash
ros2 run pybullet_robot velocity_commander
```

The robot will:

1. move forward
2. rotate
3. move forward again
4. stop

---

## Why there are two packages

The project uses two packages because the custom action needs to be generated separately from the Python node code.

```text
pybullet_robot_interfaces
```

contains:

```text
MoveDistance.action
```

It uses `ament_cmake` and ROS interface generation.

```text
pybullet_robot
```

contains the simulator and Python nodes.

This also means another package can use the action definition without depending on PyBullet or the simulator.

---

## Useful commands

List topics:

```bash
ros2 topic list
```

List services:

```bash
ros2 service list
```

List actions:

```bash
ros2 action list
```

Inspect the custom action:

```bash
ros2 interface show \
  pybullet_robot_interfaces/action/MoveDistance
```

List package executables:

```bash
ros2 pkg executables pybullet_robot
```

---

## Notes

The robot is intentionally simple. It is just a box created directly in PyBullet rather than a full URDF-based robot.

The main goal of this project is to understand how ROS 2 communication works before adding more complex robot models, controllers, sensors, or navigation.

A few good next steps would be:

* add a URDF robot
* add a launch file
* add command timeout protection
* add action cancellation from the Python client
* publish simulated sensor data
* add TF frames
* connect the example to RViz

---

## License

This project is available under the Apache 2.0 License.

