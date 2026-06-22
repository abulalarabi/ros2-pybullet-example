import rclpy
from rclpy.node import Node

from geometry_msgs.msg import Twist

class VelocityCommander(Node):

    def __init__(self):
        super().__init__('velocity_commander')
        self.publisher = self.create_publisher(Twist, '/robot/cmd_vel', 10)

        self.start_time = self.get_clock().now()

        self.timer = self.create_timer(0.1, self.timer_callback)

        self.finished = False

    def timer_callback(self):
        if self.finished:
            return
        
        elapsed_time = (self.get_clock().now() - self.start_time).nanoseconds / 1e9
        
        command = Twist()

        if elapsed_time < 3.0:
            # move forward for three seconds
            command.linear.x = 0.5
            command.angular.z = 0.0

        elif elapsed_time < 5:
            # turn counterclockwise for two seconds
            command.linear.x = 0.0
            command.angular.z = 0.5
        
        elif elapsed_time < 8:
            # move backward for three seconds
            command.linear.x = -0.5
            command.angular.z = 0.0
        else:
            # stop the robot
            command.linear.x = 0.0
            command.angular.z = 0.0

            self.finished = True
            self.get_logger().info('Robot has finished its task.')
        
        self.publisher.publish(command)

def main(args=None):
    rclpy.init(args=args)

    node = VelocityCommander()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()

