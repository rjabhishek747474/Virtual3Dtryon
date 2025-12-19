#!/usr/bin/env python3
"""
Isolated PIFuHD Runner Script
This script runs PIFuHD inference in a separate Python process to avoid argparse conflicts.
Called as a subprocess by the main FastAPI service.

Usage:
    python pifuhd_runner.py --input <image_path> --output <output_dir> [--resolution 512]
"""

import sys
import os
import argparse
import json

# Set up paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PIFUHD_DIR = os.path.join(SCRIPT_DIR, 'models', 'pifuhd')
sys.path.insert(0, PIFUHD_DIR)

def main():
    # Parse our arguments BEFORE importing PIFuHD (which has its own argparse)
    parser = argparse.ArgumentParser(description='PIFuHD Runner')
    parser.add_argument('--input', type=str, required=True, help='Input image path')
    parser.add_argument('--output', type=str, required=True, help='Output directory')
    parser.add_argument('--resolution', type=int, default=512, help='Reconstruction resolution')
    parser.add_argument('--checkpoint', type=str, 
                        default=os.path.join(PIFUHD_DIR, 'checkpoints', 'pifuhd.pt'),
                        help='Path to PIFuHD checkpoint')
    args = parser.parse_args()
    
    # Validate inputs
    if not os.path.exists(args.input):
        print(json.dumps({'success': False, 'error': f'Input image not found: {args.input}'}))
        sys.exit(1)
    
    if not os.path.exists(args.checkpoint):
        print(json.dumps({'success': False, 'error': f'Checkpoint not found: {args.checkpoint}'}))
        sys.exit(1)
    
    # Create output directory
    os.makedirs(args.output, exist_ok=True)
    
    # Create input directory for PIFuHD (it expects a directory with images)
    input_dir = os.path.join(args.output, 'input')
    os.makedirs(input_dir, exist_ok=True)
    
    # Copy/link input image to input directory
    import shutil
    input_filename = os.path.basename(args.input)
    input_path = os.path.join(input_dir, input_filename)
    shutil.copy2(args.input, input_path)
    
    # Also need to create a simple OpenPose-like keypoints file
    # PIFuHD expects pose estimation - we'll create a dummy one
    keypoints_file = os.path.join(input_dir, input_filename.replace('.png', '_keypoints.json').replace('.jpg', '_keypoints.json'))
    
    # Create dummy keypoints (centered standing pose)
    # This is a simplified version - real implementation should use OpenPose
    from PIL import Image
    img = Image.open(args.input)
    w, h = img.size
    
    # Create approximate keypoints for a standing person (OpenPose COCO format)
    # 18 keypoints: nose, neck, shoulders, elbows, wrists, hips, knees, ankles, eyes, ears
    cx, cy = w // 2, h // 2
    keypoints = {
        "version": 1.3,
        "people": [{
            "person_id": [-1],
            "pose_keypoints_2d": [
                # Format: x, y, confidence (for each of 18 keypoints)
                cx, h * 0.12, 0.9,      # 0: nose
                cx, h * 0.18, 0.9,      # 1: neck
                cx - w * 0.15, h * 0.22, 0.9,  # 2: right shoulder
                cx - w * 0.20, h * 0.38, 0.9,  # 3: right elbow
                cx - w * 0.22, h * 0.52, 0.9,  # 4: right wrist
                cx + w * 0.15, h * 0.22, 0.9,  # 5: left shoulder
                cx + w * 0.20, h * 0.38, 0.9,  # 6: left elbow
                cx + w * 0.22, h * 0.52, 0.9,  # 7: left wrist
                cx - w * 0.08, h * 0.52, 0.9,  # 8: right hip
                cx - w * 0.10, h * 0.72, 0.9,  # 9: right knee
                cx - w * 0.10, h * 0.92, 0.9,  # 10: right ankle
                cx + w * 0.08, h * 0.52, 0.9,  # 11: left hip
                cx + w * 0.10, h * 0.72, 0.9,  # 12: left knee
                cx + w * 0.10, h * 0.92, 0.9,  # 13: left ankle
                cx - w * 0.03, h * 0.10, 0.9,  # 14: right eye
                cx + w * 0.03, h * 0.10, 0.9,  # 15: left eye
                cx - w * 0.06, h * 0.12, 0.9,  # 16: right ear
                cx + w * 0.06, h * 0.12, 0.9,  # 17: left ear
            ],
            "face_keypoints_2d": [],
            "hand_left_keypoints_2d": [],
            "hand_right_keypoints_2d": [],
            "pose_keypoints_3d": [],
            "face_keypoints_3d": [],
            "hand_left_keypoints_3d": [],
            "hand_right_keypoints_3d": []
        }]
    }
    
    with open(keypoints_file, 'w') as f:
        json.dump(keypoints, f)
    
    print(f"Prepared input: {input_path}", file=sys.stderr)
    print(f"Created keypoints: {keypoints_file}", file=sys.stderr)
    
    # Now run PIFuHD reconstruction
    try:
        # Import PIFuHD modules
        from apps.recon import reconWrapper
        
        # Set up PIFuHD command arguments
        results_path = args.output
        cmd = [
            '--dataroot', input_dir,
            '--results_path', results_path,
            '--loadSize', '1024',
            '--resolution', str(args.resolution),
            '--load_netMR_checkpoint_path', args.checkpoint,
            '--start_id', '0',
            '--end_id', '1'
        ]
        
        print(f"Running PIFuHD with args: {cmd}", file=sys.stderr)
        
        # Run reconstruction
        reconWrapper(cmd, use_rect=False)
        
        # Find the output mesh file
        recon_dir = os.path.join(results_path, 'pifuhd', 'recon')
        if not os.path.exists(recon_dir):
            # Try alternate path structure
            for root, dirs, files in os.walk(results_path):
                for f in files:
                    if f.endswith('.obj'):
                        recon_dir = root
                        break
        
        mesh_files = []
        if os.path.exists(recon_dir):
            mesh_files = [f for f in os.listdir(recon_dir) if f.endswith('.obj')]
        
        if mesh_files:
            mesh_path = os.path.join(recon_dir, mesh_files[0])
            print(json.dumps({
                'success': True,
                'mesh_path': mesh_path,
                'format': 'obj'
            }))
        else:
            # Search for any .obj file in output directory
            for root, dirs, files in os.walk(results_path):
                for f in files:
                    if f.endswith('.obj'):
                        mesh_path = os.path.join(root, f)
                        print(json.dumps({
                            'success': True,
                            'mesh_path': mesh_path,
                            'format': 'obj'
                        }))
                        sys.exit(0)
            
            print(json.dumps({
                'success': False,
                'error': 'No mesh file generated',
                'searched_dir': results_path
            }))
            sys.exit(1)
            
    except Exception as e:
        import traceback
        print(json.dumps({
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        }))
        sys.exit(1)


if __name__ == '__main__':
    main()
