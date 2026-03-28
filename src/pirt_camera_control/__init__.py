"""pirt-camera-control CLI stub."""
import argparse


def main():
    parser = argparse.ArgumentParser(description='pirt camera control utility')
    parser.add_argument('--version', action='version', version='1.0.0')
    parser.add_argument('--list-cameras', action='store_true', help='List available cameras')
    parser.add_argument('--take-snapshot', metavar='OUTPUT', help='Take snapshot to OUTPUT file')
    args = parser.parse_args()

    if args.list_cameras:
        print('No cameras found (stub).')
        return 0

    if args.take_snapshot:
        path = args.take_snapshot
        print(f'Stub: saving snapshot to {path}')
        with open(path, 'w') as f:
            f.write('sample snapshot data')
        print('Snapshot saved.')
        return 0

    print('pirt-camera-control: no action requested. Use --help for usage')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
