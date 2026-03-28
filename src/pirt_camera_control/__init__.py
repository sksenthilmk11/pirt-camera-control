"""pirt-camera-control multi-backend camera utility."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

from . import config


def _has_module(module_name):
    try:
        __import__(module_name)
        return True
    except ImportError:
        return False


def list_picamera():
    if not _has_module('picamera'):
        return []

    try:
        import picamera
        with picamera.PiCamera() as cam:
            # Simple probe for module availability
            return ['Raspberry Pi Camera Module']
    except Exception:
        return []


def list_opencv(max_index=config.OPENCV_MAX_INDEX):
    if not _has_module('cv2'):
        return []

    import cv2
    cameras = []
    for idx in range(max_index):
        cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_V4L2)
        if cap.isOpened():
            cameras.append(f'OpenCV camera index {idx}')
            cap.release()
        else:
            cap.release()
    return cameras


def list_gphoto2():
    if not shutil_which('gphoto2'):
        return []

    try:
        result = subprocess.run(['gphoto2', '--auto-detect'], capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            return []

        lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        # Skip header lines
        detected = []
        for line in lines:
            if line.startswith('Model') or line.startswith('----'):
                continue
            if '\t' in line or '  ' in line:
                detected.append(line)
        return detected
    except Exception:
        return []


def shutil_which(cmd):
    from shutil import which
    return which(cmd) is not None


def get_camera_candidates():
    candidates = []
    candidates.extend(list_picamera())
    candidates.extend(list_opencv())
    candidates.extend(list_gphoto2())
    return candidates


def capture_picamera(output_path):
    import picamera
    with picamera.PiCamera() as cam:
        cam.resolution = config.PICAMERA_RESOLUTION
        cam.capture(str(output_path))


def capture_opencv(output_path, camera_index=0):
    import cv2
    cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_V4L2)
    if not cap.isOpened():
        raise RuntimeError(f'OpenCV camera index {camera_index} not available')

    ret, frame = cap.read()
    cap.release()
    if not ret or frame is None:
        raise RuntimeError('OpenCV failed to read camera frame')

    if not cv2.imwrite(str(output_path), frame):
        raise RuntimeError(f'OpenCV failed to write snapshot to {output_path}')


def capture_gphoto2(output_path):
    if not shutil_which('gphoto2'):
        raise RuntimeError('gphoto2 binary not found')

    output_dir = output_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    cmd = ['gphoto2', '--capture-image-and-download', '--filename', str(output_path)]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=config.GPHOTO2_TIMEOUT)
    if result.returncode != 0:
        raise RuntimeError('gphoto2 capture failed: ' + result.stderr.strip())


def main():
    parser = argparse.ArgumentParser(description='pirt camera control utility')
    parser.add_argument('--version', action='version', version='1.0.0')
    parser.add_argument('--list-cameras', action='store_true', help='List available cameras')
    parser.add_argument('--take-snapshot', metavar='OUTPUT', help='Take snapshot to OUTPUT file')
    parser.add_argument('--backend', choices=['auto', 'picamera', 'opencv', 'gphoto2'], default=config.DEFAULT_BACKEND, help='Camera backend to use')
    parser.add_argument('--camera-index', type=int, default=config.DEFAULT_CAMERA_INDEX, help='OpenCV camera index to use (for opencv backend)')
    args = parser.parse_args()

    if args.list_cameras:
        cameras = get_camera_candidates()
        if cameras:
            print('Detected cameras:')
            for cam in cameras:
                print(' -', cam)
            return 0

        print('No cameras detected.')
        print('Please check your camera connections, ensure drivers are installed, or try a different backend.')
        return 0

    if args.take_snapshot:
        output_path = Path(args.take_snapshot)
        backend = args.backend

        tried = []
        errors = []

        def _run_backend(fn, name):
            try:
                fn(output_path)
                print(f'Snapshot saved by {name} to {output_path}')
                return True
            except Exception as exc:
                errors.append(f'{name}: {exc}')
                return False

        if backend == 'picamera' or backend == 'auto':
            if _has_module('picamera'):
                if _run_backend(capture_picamera, 'picamera'):
                    return 0
            else:
                errors.append('picamera module not installed')

        if backend == 'opencv' or backend == 'auto':
            if _has_module('cv2'):
                if _run_backend(lambda p: capture_opencv(p, camera_index=args.camera_index), 'opencv'):
                    return 0
            else:
                errors.append('opencv-python module not installed')

        if backend == 'gphoto2' or backend == 'auto':
            if shutil_which('gphoto2'):
                if _run_backend(capture_gphoto2, 'gphoto2'):
                    return 0
            else:
                errors.append('gphoto2 binary not found')

        print('Snapshot failed. Attempted backends:')
        for msg in errors:
            print(' -', msg)
        return 1

    print('pirt-camera-control: no action requested. Use --help for usage')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
