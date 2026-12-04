import colorsys

import cv2
import matplotlib.pyplot as plt
import numpy as np

from src.definitions import SRC_DIR


def plot_color_histogram(image: np.ndarray, top_n: int = 30):
    """
    Plot the most frequent RGB colors in an image.

    Args:
        image: Image as a NumPy array (OpenCV BGR format).
        top_n: Number of most frequent colors to display.
    """

    # Convert BGR to RGB
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Flatten image into an array of RGB pixels
    pixels = image_rgb.reshape(-1, 3)

    # Count unique RGB colors
    colors, counts = np.unique(pixels, axis=0, return_counts=True)

    # Sort by frequency (descending)
    sorted_indices = np.argsort(counts)[::-1]

    colors = colors[sorted_indices][:top_n]
    counts = counts[sorted_indices][:top_n]

    # Create RGB colors for matplotlib (0-1 range)
    bar_colors = colors / 255.0

    # Format RGB labels
    labels = [f"({r}, {g}, {b})" for r, g, b in colors]

    # Plot
    plt.figure(figsize=(14, 6))

    plt.bar(range(len(colors)), counts, color=bar_colors, edgecolor="black")

    plt.xticks(range(len(colors)), labels, rotation=60, ha="right")

    plt.xlabel("RGB values")
    plt.ylabel("Pixel count")
    plt.title(f"Top {len(colors)} most frequent colors")

    plt.tight_layout()
    plt.show()

    return list(zip(map(tuple, colors), counts))


if __name__ == "__main__":
    image_name = "grass_overlay_4.png"
    # image_name = "grass_area_night.png"
    image_path = SRC_DIR / "assets/images/local/pokeradar" / image_name

    image = cv2.imread(str(image_path))
    color_frequencies = plot_color_histogram(image, top_n=30)

    print("IMAGE:", image_name)
    for rgb, count in color_frequencies:
        h, s, v = colorsys.rgb_to_hsv(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)

        print(
            f"RGB: ({int(rgb[0]):3d}, {int(rgb[1]):3d}, {int(rgb[2]):3d}) | HSV: ({round(360*h):3}, {round(255*s):3}, {round(255*v):3}) | Count: {count}"
        )
