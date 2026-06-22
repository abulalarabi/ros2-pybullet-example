import sys

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node

from pybullet_robot_interfaces.action import MoveDistance


class MoveDistanceClient(Node):

    def __init__(self):
        super().__init__('move_distance_client')
        
        self.action_client = ActionClient(
            self,
            MoveDistance,
            'robot/move_distance'
        )
    
    def send_goal(self, distance, speed):
        goal_message = MoveDistance.Goal()

        goal_message.distance = distance
        goal_message.speed = speed

        self.get_logger().info(
            "Waiting for action server..."
        )

        self.action_client.wait_for_server()

        self.send_goal_future = self.action_client.send_goal_async(
            goal_message,
            feedback_callback=self.feedback_callback
        )

        self.send_goal_future.add_done_callback(self.goal_response_callback)
    
    def goal_response_callback(self, future):
        goal_handle = future.result()

        if not goal_handle.accepted:
            self.get_logger().warning("Goal was rejected.")
            rclpy.shutdown()
            return
        
        self.get_logger().info("Goal was accepted.")

        self.result_future = goal_handle.get_result_async()
        self.result_future.add_done_callback(self.result_callback)

    def feedback_callback(self, feedback_message):
        feedback = feedback_message.feedback
        self.get_logger().info(f"Feedback: {feedback}")

    def result_callback(self, future):
        wrapped_result = future.result()
        result = wrapped_result.result
        self.get_logger().info(f"Result: {result}")

        rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)

    node = MoveDistanceClient()

    distance = 2.0
    speed = 0.4

    if len(sys.argv) >= 2:
        distance = float(sys.argv[1])
    if len(sys.argv) >= 3:
        speed = float(sys.argv[2])

    node.send_goal(distance, speed)

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            rclpy.shutdown()

        node.destroy_node()

if __name__ == "__main__":
    main()