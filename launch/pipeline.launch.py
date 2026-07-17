from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import LoadComposableNodes, Node
from launch_ros.descriptions import ComposableNode
from ament_index_python.packages import get_package_share_directory
import os
import yaml

def load_ros_parameters(path, section):
    with open(path, 'r') as f:
        all_params = yaml.safe_load(f)
    section_data = all_params.get(section, {})
    return section_data.get('ros__parameters', {})

def generate_launch_description():
    config_path = os.path.join(
        get_package_share_directory('depth_rois_fusion_pipeline'),
        'config',
        'config.yaml'
    )

    declare_pointcloud_container_name = DeclareLaunchArgument(
        'pointcloud_container_name',
        default_value='pointcloud_container',
        description=(
            'depth_rois_fusion_node をロードする既存の component_container 名。'
            'pointcloud を publish するノードと同一コンテナに乗せることで、'
            'プロセス間コピーを回避する（autoware.launch.xml の '
            'pointcloud_container_name と揃えること）。'
        ),
    )

    # depth_rois_fusion_node は /sensing/lidar/concatenated/pointcloud を購読するため、
    # それを publish しているノードと同じ component_container へ load し、
    # intra-process 通信でプロセス間コピーを回避する。
    depth_rois_fusion_node = LoadComposableNodes(
        target_container=LaunchConfiguration('pointcloud_container_name'),
        composable_node_descriptions=[
            ComposableNode(
                package='depth_rois_fusion',
                plugin='DepthImageGenerator',
                name='depth_rois_fusion_node',
                parameters=[load_ros_parameters(config_path, 'depth_rois_fusion_node')],
                extra_arguments=[{'use_intra_process_comms': True}],
            ),
        ],
    )

    return LaunchDescription([
        declare_pointcloud_container_name,
        depth_rois_fusion_node,
        Node(
            package='object_on_lanelet_checker',
            executable='object_on_lanelet_checker_node',
            name='object_on_lanelet_checker_node',
            parameters=[load_ros_parameters(config_path, 'object_on_lanelet_checker_node')],
            output='screen'
        ),
        Node(
            package='objects_filter',
            executable='objects_filter_node',
            name='objects_filter_node',
            parameters=[load_ros_parameters(config_path, 'objects_filter_node')],
            output='screen'
        )
    ])
