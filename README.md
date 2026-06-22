# PyBullet Robot with ROS 2

A small ROS 2 project for controlling a robot inside a PyBullet simulation.

The robot listens for velocity commands through a `Twist` topic and uses a custom ROS 2 action for moving a requested distance.

This project is mainly for experimenting with ROS 2, Python, custom interfaces, and PyBullet.

## Packages

The workspace contains two packages:

```text
ros2_pybullet_ws/
└── src/
    ├── pybullet_robot/
    └── pybullet_robot_interfaces/
```

### `pybullet_robot`

The main Python package. It contains the ROS 2 nodes and PyBullet simulation code.

Main dependencies:

* `rclpy`
* `geometry_msgs`
* `std_srvs`
* `pybullet_robot_interfaces`
* `pybullet`

### `pybullet_robot_interfaces`

Contains the custom ROS 2 interfaces used by the project.

Currently, it defines:

```text
action/MoveDistance.action
```

## Requirements

Before running the project, make sure you have:

* ROS 2 installed
* Python 3
* Colcon
* PyBullet

Install PyBullet with:

```bash
pip install pybullet
```

You may also need ROS dependency tools:

```bash
sudo apt install python3-colcon-common-extensions python3-rosdep
```

## Setup

Clone the repository into a ROS 2 workspace:

```bash
mkdir -p ~/ros2_pybullet_ws/src
cd ~/ros2_pybullet_ws/src

git clone <your-repository-url>
```

Install the ROS dependencies:

```bash
cd ~/ros2_pybullet_ws
rosdep install --from-paths src --ignore-src -r -y
```

Build the workspace:

```bash
colcon build
```

Source it:

```bash
source install/setup.bash
```

You will need to source the workspace again whenever you open a new terminal.

## Running the Robot

Run the main robot node:

```bash
ros2 run pybullet_robot robot_node
```

The exact executable name may be different depending on the entry points defined in `setup.py`.

## Sending Velocity Commands

The robot listens for `geometry_msgs/msg/Twist` messages on:

```text
/robot/cmd_vel
```

For example, this command moves the robot forward:

```bash
ros2 topic pub --once /robot/cmd_vel geometry_msgs/msg/Twist \
"{linear: {x: 1.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

To rotate the robot:

```bash
ros2 topic pub --once /robot/cmd_vel geometry_msgs/msg/Twist \
"{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 1.0}}"
```

To stop it:

```bash
ros2 topic pub --once /robot/cmd_vel geometry_msgs/msg/Twist \
"{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

## Custom Action

The project includes a custom action called:

```text
MoveDistance
```

You can inspect its generated definition with:

```bash
ros2 interface show pybullet_robot_interfaces/action/MoveDistance
```

To see available action servers:

```bash
ros2 action list
```

To inspect an action:

```bash
ros2 action info /move_distance
```

The action name may be different depending on the name used by the action server.

## Useful ROS 2 Commands

List active nodes:

```bash
ros2 node list
```

List topics:

```bash
ros2 topic list
```

Check messages being sent to the robot:

```bash
ros2 topic echo /robot/cmd_vel
```

Check the topic type:

```bash
ros2 topic type /robot/cmd_vel
```

## Rebuilding After Changes

After changing Python code or interface definitions, rebuild the workspace:

```bash
cd ~/ros2_pybullet_ws
colcon build --symlink-install
source install/setup.bash
```

When changing an action, message, or service definition, it is sometimes helpful to do a clean build:

```bash
rm -rf build install log
colcon build
source install/setup.bash
```

## Project Status

This is a learning and experimental project, so things may change as new features are added.

Some possible next steps:

* Add launch files
* Add more robot models
* Add sensors
* Add obstacle detection
* Improve the distance action
* Add keyboard or joystick control
* Add automated tests

## License

Add your chosen license here. For example:

```text
MIT License
```

