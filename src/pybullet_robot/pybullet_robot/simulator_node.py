import math
import threading
import time

import pybullet as pb
import pybullet_data

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node

from geometry_msgs.msg import PoseStamped
from geometry_msgs.msg import Twist
from std_srvs.srv import Empty

from pybullet_robot_interfaces.action import MoveDistance

class PyBulletRobotNode(Node):
    def __init__(self):
        super().__init__('pybullet_robot_node')

        # A reentrant callback group lets timers, services, topics, and actions
        # execute concurrently when a MultiThreadedExecutor is used.
        self.callback_group = ReentrantCallbackGroup()

        # Lock shared state because action, time, service, and topic callbacks
        # may run in different executor threads
        self.state_lock = threading.Lock()

        # current commanded planar velocities:
        self.command_linear_x = 0.0
        self.command_linear_y = 0.0
        self.command_angular_z = 0.0

        # True while an action owns the robot motion
        self.action_active = False

        # Connect to pybullet
        self.physics_client = pb.connect(pb.GUI)

        if self.physics_client < 0:
            raise RuntimeError("Failed to connect to PyBullet")
        
        pb.setAdditionalSearchPath(pybullet_data.getDataPath())
        pb.setGravity(0, 0, -9.81)
        pb.setTimeStep(1.0 / 240.0)

        # load ground plane
        self.ground_id = pb.loadURDF("plane.urdf")

        # create a simple box shaped robot
        self.robot_start_position = [0, 0, 0.25]
        self.robot_start_orientation = pb.getQuaternionFromEuler([0, 0, 0])

        self.robot_id = self.create_robot()

        # topic subscriber: velocity commands
        self.cmd_vel_subscription = self.create_subscription(
            Twist,
            '/robot/cmd_vel',
            self.cmd_vel_callback,
            10,
            callback_group=self.callback_group
        )

        # topic publisher: robot pose
        self.pose_publisher = self.create_publisher(
            PoseStamped,
            '/robot/pose',
            10
        )

        # service server: reset simulation
        self.reset_service = self.create_service(
            Empty,
            '/robot/reset',
            self.reset_callback,
            callback_group=self.callback_group
        )

        # action server: move a requested distance
        self.move_action_server = ActionServer(
            self,
            MoveDistance,
            'robot/move_distance',
            execute_callback = self.execute_move_callback,
            goal_callback = self.goal_callback,
            cancel_callback = self.cancel_callback,
            callback_group=self.callback_group
        )

        self.physics_timer = self.create_timer(
            1.0 / 240.0,
            self.physics_step_callback,
            callback_group=self.callback_group
        )

        # Pose is published at 20 Hz
        self.pose_timer = self.create_timer(
            1.0 / 20.0,
            self.publish_pose_callback,
            callback_group=self.callback_group
        )

        self.get_logger().info("PyBullet robot simulation initialized.")
        self.get_logger().info("Subscribed to /robot/cmd_vel")
        self.get_logger().info("Publishing robot pose to /robot/pose")
        self.get_logger().info("Service: /robot/reset")
        self.get_logger().info("Action: /robot/move_distance")
    

    def create_robot(self):
        half_extents = [0.3, 0.2, 0.2]

        collision_shape = pb.createCollisionShape(
            shapeType=pb.GEOM_BOX,
            halfExtents=half_extents
        )

        visual_shape = pb.createVisualShape(
            shapeType=pb.GEOM_BOX,
            halfExtents=half_extents,
            rgbaColor=[0.2, 0.5, 0.9, 1.0],
        )

        robot_id = pb.createMultiBody(
            baseMass = 2.0,
            baseCollisionShapeIndex=collision_shape,
            baseVisualShapeIndex=visual_shape,
            basePosition = self.robot_start_position,
            baseOrientation = self.robot_start_orientation
        )

        # reduce unwanted sliding and angular momentum
        pb.changeDynamics(
            robot_id,
            -1,
            lateralFriction=0.8,
            linearDamping=0.2,
            angularDamping=0.4
        )

        return robot_id
    
    def cmd_vel_callback(self, message):
        # the action receives priority.
        # Topic commands are ignored while an action goal is being executed.

        with self.state_lock:
            if self.action_active:
                self.get_logger().debug(
                    "Ignoring cmd_vel because an action is active."
                )
                return
            
            self.command_linear_x = message.linear.x
            self.command_linear_y = message.linear.y
            self.command_angular_z = message.angular.z

    def physics_step_callback(self):
        # Apply the latest command and advance the pybullet simulation.

        with self.state_lock:
            linear_x = self.command_linear_x
            linear_y = self.command_linear_y
            angular_z = self.command_angular_z
        
        position, orientation = pb.getBasePositionAndOrientation(self.robot_id)

        # the command is interpreted in the robot's local frame.
        rotation_matrix = pb.getMatrixFromQuaternion(orientation)

        world_velocity_x = (
            rotation_matrix[0] * linear_x + rotation_matrix[1] * linear_y
        )
        world_velocity_y = (
            rotation_matrix[3] * linear_x + rotation_matrix[4] * linear_y
        )
        
        pb.resetBaseVelocity(
            self.robot_id,
            linearVelocity=[world_velocity_x, world_velocity_y, 0],
            angularVelocity=[0, 0, angular_z]
        )

        pb.stepSimulation()

    def publish_pose_callback(self):
        # publish the current pose of the robot.

        position, orientation = pb.getBasePositionAndOrientation(self.robot_id)

        message = PoseStamped()

        message.header.stamp = self.get_clock().now().to_msg()
        message.header.frame_id = "world"
        message.pose.position.x = position[0]
        message.pose.position.y = position[1]
        message.pose.position.z = position[2]
        message.pose.orientation.x = orientation[0]
        message.pose.orientation.y = orientation[1]
        message.pose.orientation.z = orientation[2]
        message.pose.orientation.w = orientation[3]

        self.pose_publisher.publish(message)

    def reset_callback(self, request, response):
        # reset the robot to its initial position and orientation.

        del request

        with self.state_lock:
            self.command_linear_x = 0.0
            self.command_linear_y = 0.0
            self.command_angular_z = 0.0

            pb.resetBasePositionAndOrientation(
                self.robot_id,
                self.robot_start_position,
                self.robot_start_orientation
            )

            pb.resetBaseVelocity(
                self.robot_id,
                linearVelocity=[0, 0, 0],
                angularVelocity=[0, 0, 0]
            )
        
        self.get_logger().info("Robot reset.")

        return response
    
    def goal_callback(self, goal_request):
        # validate an incoming action goal

        if goal_request.distance == 0.0:
            self.get_logger().warning(
                "Rejected goal with distance 0.0"
            )
            return GoalResponse.REJECT
        
        if goal_request.speed  <= 0.0:
            self.get_logger().warning(
                "Rejected goal with speed 0.0"
            )
            return GoalResponse.REJECT
        
        with self.state_lock:
            if self.action_active:
                self.get_logger().warning(
                    "Rejected goal while action is active"
                )
                return GoalResponse.REJECT
        
        self.get_logger().info("Accepted goal.")
        self.get_logger().info("Distance: {}".format(goal_request.distance))
        self.get_logger().info("Speed: {}".format(goal_request.speed))

        return GoalResponse.ACCEPT
    

    def cancel_callback(self, goal_handle):
        # accept a cancellation request from an action client

        del goal_handle
        self.get_logger().info("Cancellation request received.")
        return CancelResponse.ACCEPT
    
    def stop_robot(self):
        with self.state_lock:
            self.command_linear_x = 0.0
            self.command_linear_y = 0.0
            self.command_angular_z = 0.0
        
        pb.resetBaseVelocity(
            self.robot_id,
            linearVelocity=[0, 0, 0],
            angularVelocity=[0, 0, 0]
        )

        self.get_logger().info("Robot stopped.")
    
    def calculate_planar_distance(self, start_pos, end_pos):
        return math.sqrt((end_pos[0] - start_pos[0]) ** 2 + (end_pos[1] - start_pos[1]) ** 2)
    
    def execute_move_callback(self, goal_handle):
        # execute a move action
        
        requested_distance = goal_handle.request.distance
        requested_speed = goal_handle.request.speed

        self.get_logger().info("Executing move action.")
        self.get_logger().info("Distance: {}".format(requested_distance))
        self.get_logger().info("Speed: {}".format(requested_speed))

        result = MoveDistance.Result()
        feedback = MoveDistance.Feedback()

        with self.state_lock:
            self.action_active = True

            # positive distance means forward
            direction = 1.0 if requested_distance > 0 else -1.0

            self.command_linear_x = direction * requested_speed
            self.command_linear_y = 0.0
            self.command_angular_z = 0.0
        
        start_position, _ = pb.getBasePositionAndOrientation(self.robot_id)

        target_distance = abs(requested_distance)
        distance_traveled = 0.0

        try:
            while distance_traveled < target_distance:
                if goal_handle.is_cancel_requested:
                    self.stop_robot()

                    with self.state_lock:
                        self.action_active = False
                    
                    goal_handle.cancelled()

                    result.success = False
                    result.final_distance = distance_traveled
                    result.message = "Action cancelled."

                    return result
                
                current_position, _ = pb.getBasePositionAndOrientation(self.robot_id)

                distance_traveled = self.calculate_planar_distance(
                    start_position,
                    current_position
                )

                feedback.distance_traveled = distance_traveled
                feedback.distance_remaining = max(
                    0.0,
                    target_distance - distance_traveled
                )

                goal_handle.publish_feedback(feedback)

                # feedback is sent at 10 Hz
                time.sleep(0.1)
            
            self.stop_robot()

            with self.state_lock:
                self.action_active = False

            goal_handle.succeed()

            result.success = True
            result.final_distance = distance_traveled
            result.message = "Action completed successfully."

            return result
        except Exception as e:
            self.stop_robot()

            with self.state_lock:
                self.action_active = False

            result.success = False
            result.final_distance = distance_traveled
            result.message = f"Action failed: {str(e)}"

            return result
        
    def destroy_node(self):
        self.move_action_server.destroy()

        if pb.isConnected():
            pb.disconnect()
        
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)

    node = PyBulletRobotNode()

    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)

    try:
        executor.spin()
    except KeyboardInterrupt:
        node.get_logger().info("Keyboard interrupt received, shutting down...")
    finally:
        executor.shutdown()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
