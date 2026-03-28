from setuptools import setup, find_packages

setup(
    name='pirt-camera-control',
    version='1.0.0',
    packages=find_packages(where='src'),
    package_dir={'': 'src'},
    entry_points={
        'console_scripts': [
            'pirt-camera-control=pirt_camera_control:main',
        ],
    },
)
