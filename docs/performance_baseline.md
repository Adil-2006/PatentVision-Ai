# PatentVision AI – Performance Baseline

Project: 5  |  Images: 7  |  Total time: 32.98 s  |  Peak RAM: N/A

| Image | Stage | Time | RAM Before | RAM After |
|-------|-------|------:|-----------:|-----------:|
| (model warmup) | rembg session init | 15.99 s | N/A | N/A |
| img 80 (Front) | storage.read_bytes | 0.01 s | N/A | N/A |
| img 80 (Front) | load_image | 0.25 s | N/A | N/A |
| img 80 (Front) | load | 0.07 s | N/A | N/A |
| img 80 (Front) | background_removal | 0.49 s | N/A | N/A |
| img 80 (Front) | localization | 0.04 s | N/A | N/A |
| img 80 (Front) | segmentation | 3.04 s | N/A | N/A |
| img 80 (Front) | mask_validation | 0.21 s | N/A | N/A |
| img 80 (Front) | contour_extraction | 0.40 s | N/A | N/A |
| img 80 (Front) | branding_cleanup | 0.01 s | N/A | N/A |
| img 80 (Front) | rendering | 0.64 s | N/A | N/A |
| img 80 (Front) | output_validation | 0.16 s | N/A | N/A |
| img 81 (Rear) | storage.read_bytes | 0.01 s | N/A | N/A |
| img 81 (Rear) | load_image | 0.08 s | N/A | N/A |
| img 81 (Rear) | load | 0.07 s | N/A | N/A |
| img 81 (Rear) | background_removal | 0.47 s | N/A | N/A |
| img 81 (Rear) | localization | 0.04 s | N/A | N/A |
| img 81 (Rear) | segmentation | 3.40 s | N/A | N/A |
| img 81 (Rear) | mask_validation | 0.17 s | N/A | N/A |
| img 81 (Rear) | contour_extraction | 0.13 s | N/A | N/A |
| img 81 (Rear) | branding_cleanup | 0.00 s | N/A | N/A |
| img 81 (Rear) | rendering | 0.17 s | N/A | N/A |
| img 81 (Rear) | output_validation | 0.05 s | N/A | N/A |
| img 82 (Bottom) | storage.read_bytes | 0.02 s | N/A | N/A |
| img 82 (Bottom) | load_image | 0.07 s | N/A | N/A |
| img 82 (Bottom) | load | 0.08 s | N/A | N/A |
| img 82 (Bottom) | background_removal | 0.44 s | N/A | N/A |
| img 82 (Bottom) | localization | 0.02 s | N/A | N/A |
| img 82 (Bottom) | segmentation | 4.14 s | N/A | N/A |
| img 82 (Bottom) | mask_validation | 0.17 s | N/A | N/A |
| img 82 (Bottom) | contour_extraction | 0.12 s | N/A | N/A |
| img 82 (Bottom) | branding_cleanup | 0.00 s | N/A | N/A |
| img 82 (Bottom) | rendering | 0.19 s | N/A | N/A |
| img 82 (Bottom) | output_validation | 0.07 s | N/A | N/A |
| img 83 (Left) | storage.read_bytes | 0.02 s | N/A | N/A |
| img 83 (Left) | load_image | 0.08 s | N/A | N/A |
| img 83 (Left) | load | 0.08 s | N/A | N/A |
| img 83 (Left) | background_removal | 0.62 s | N/A | N/A |
| img 83 (Left) | localization | 0.04 s | N/A | N/A |
| img 83 (Left) | segmentation | 5.34 s | N/A | N/A |
| img 83 (Left) | mask_validation | 0.23 s | N/A | N/A |
| img 83 (Left) | contour_extraction | 0.19 s | N/A | N/A |
| img 83 (Left) | branding_cleanup | 0.00 s | N/A | N/A |
| img 83 (Left) | rendering | 0.23 s | N/A | N/A |
| img 83 (Left) | output_validation | 0.06 s | N/A | N/A |
| img 84 (Perspective) | storage.read_bytes | 0.02 s | N/A | N/A |
| img 84 (Perspective) | load_image | 0.04 s | N/A | N/A |
| img 84 (Perspective) | load | 0.04 s | N/A | N/A |
| img 84 (Perspective) | background_removal | 0.81 s | N/A | N/A |
| img 84 (Perspective) | localization | 0.11 s | N/A | N/A |
| img 84 (Perspective) | segmentation | 1.05 s | N/A | N/A |
| img 84 (Perspective) | mask_validation | 0.14 s | N/A | N/A |
| img 84 (Perspective) | contour_extraction | 0.11 s | N/A | N/A |
| img 84 (Perspective) | branding_cleanup | 0.00 s | N/A | N/A |
| img 84 (Perspective) | rendering | 0.17 s | N/A | N/A |
| img 84 (Perspective) | output_validation | 0.05 s | N/A | N/A |
| img 85 (Right) | storage.read_bytes | 0.02 s | N/A | N/A |
| img 85 (Right) | load_image | 0.08 s | N/A | N/A |
| img 85 (Right) | load | 0.08 s | N/A | N/A |
| img 85 (Right) | background_removal | 0.58 s | N/A | N/A |
| img 85 (Right) | localization | 0.04 s | N/A | N/A |
| img 85 (Right) | segmentation | 4.09 s | N/A | N/A |
| img 85 (Right) | mask_validation | 0.17 s | N/A | N/A |
| img 85 (Right) | contour_extraction | 0.12 s | N/A | N/A |
| img 85 (Right) | branding_cleanup | 0.00 s | N/A | N/A |
| img 85 (Right) | rendering | 0.15 s | N/A | N/A |
| img 85 (Right) | output_validation | 0.04 s | N/A | N/A |
| img 86 (Top) | storage.read_bytes | 0.02 s | N/A | N/A |
| img 86 (Top) | load_image | 0.08 s | N/A | N/A |
| img 86 (Top) | load | 0.08 s | N/A | N/A |
| img 86 (Top) | background_removal | 0.73 s | N/A | N/A |
| img 86 (Top) | localization | 0.05 s | N/A | N/A |
| img 86 (Top) | segmentation | 1.13 s | N/A | N/A |
| img 86 (Top) | mask_validation | 0.23 s | N/A | N/A |
| img 86 (Top) | contour_extraction | 0.25 s | N/A | N/A |
| img 86 (Top) | branding_cleanup | 0.00 s | N/A | N/A |
| img 86 (Top) | rendering | 0.30 s | N/A | N/A |
| img 86 (Top) | output_validation | 0.08 s | N/A | N/A |

**Total:** 32.98 s
