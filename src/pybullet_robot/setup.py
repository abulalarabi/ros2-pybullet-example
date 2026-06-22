from setuptools import find_packages, setup

package_name = 'pybullet_robot'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name],
        ),
        (
            'share/' + package_name,
            ['package.xml'],
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='arabi',
    maintainer_email='arabi.standalone@gmail.com',
    description='ROS 2 topic, service, action, and PyBullet example.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'simulator = pybullet_robot.simulator_node:main',
            'move_client = pybullet_robot.move_client:main',
            'velocity_commander = pybullet_robot.velocity_commander:main',
        ],
    },
)