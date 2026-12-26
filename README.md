# Map Frame Identification

[English](README.md) | [日本語](README.ja.md) | [繁體中文](README.tw.md)

A Python-based map frame detection system developed with OpenCV. This project aims to automatically detect rectangular grid frames from historical map images, reconstruct missing grid frames, and convert image coordinates into geographic coordinates for GIS applications.

## Overview

This project uses computer vision techniques to identify rectangular grid frames in historical index maps.

The detection algorithm is primarily designed for maps with black, regular rectangular grid frames. After detection and reconstruction, the frames can be transformed into geographic coordinates and exported as GeoJSON for further GIS applications.

## Key Features

- **Image Preprocessing**: Convert map images into grayscale and binary images to improve detection.
- **Map Frame Detection**: Detect rectangular grid frames using OpenCV.
- **Frame Filtering**: Filter detected contours based on geometric properties.
- **Missing Frame Reconstruction**: Estimate missing grid frames based on the positions and dimensions of neighboring frames.
- **Coordinate Transformation**: Convert image coordinates into geographic coordinates using the Six-Parameter Transformation.
- **GeoJSON Export**: Export transformed grid frames as GeoJSON files.

## Technologies

- Python
- OpenCV
- Docker
- GeoJSON

## Processing Workflow

### 1. Image Preprocessing

The original color map image is converted into grayscale to reduce color variations.

Adaptive Thresholding (`cv2.adaptiveThreshold`) is then applied to generate a binary image, making map frame boundaries easier to detect.

### 2. Map Frame Detection

OpenCV's `findContours()` is used to detect contours in the processed image.

The detected contours are converted into bounding rectangles and filtered according to their geometric properties.

The Extent value is calculated as:

`Extent = Contour Area / Bounding Rectangle Area`

Contours with an Extent value greater than 0.9 are retained as potential rectangular grid frames.

The system also estimates and reconstructs missing frames based on the average dimensions and relative positions of neighboring frames.

### 3. Coordinate Transformation and GeoJSON Export

After frame detection and reconstruction, image coordinates are converted into geographic coordinates using the Six-Parameter Transformation.

The transformation requires three control points, each with corresponding image coordinates and target geographic coordinates.

The resulting grid frames can be exported as GeoJSON files for further GIS applications.

## Limitations

**The current detection algorithm primarily supports complete, closed rectangular frames.**

A frame must have a fully connected and closed boundary to be reliably detected. If its boundary is incomplete, disconnected, or has missing corners, the contour may not be properly detected, resulting in detection failure.

Other limitations include:

- The algorithm performs best with black rectangular grid frames.
- Complex background features, such as rivers and administrative boundaries, may interfere with frame detection.
- Non-rectangular grid frames are not currently supported effectively.
- Red-colored grid frames may not be detected reliably.
- Missing frame reconstruction may produce inaccurate results when the surrounding background is complex.

The current implementation is therefore most suitable for historical index maps with clear, black, regular rectangular grid frames.

## Test Images

Sample images for testing can be placed in:

`image/test_images/`

Recommended test cases:

| Test Case | Description |
|---|---|
| Complete Frame | A complete and closed rectangular frame. |
| Incomplete Frame | A frame with partially disconnected boundary lines. |
| Open Frame | A rectangular frame with an open boundary or missing corner. |

These test cases demonstrate the current detection capabilities and limitations.

## Run the Project

### Environment

- Ubuntu
- Docker

### Execution

Run the following command from the project root directory:

```bash
sudo bash cmd.sh
```

The `cmd.sh` script handles Docker image building and container startup.

The Docker commands used by the script are:

```bash
docker build -t mapframeidentify image

docker run \
  -it --rm \
  -v $PWD/image/src:/src \
  -p 20000:20010 \
  mapframeidentify
```

## Web Application Usage

The web application provides an interface for automatic map frame detection, ground control point selection, coordinate transformation, and GIS data visualization.

### Step 1. Launch the Web Application

Run the following command from the project root directory:

```bash
sudo bash cmd.sh
```

After the Docker container starts, open the following URL in your web browser:

```text
http://localhost:20000
```
![Image Upload](docs/system_img/01.png)

### Step 2. Upload an Index Map Image

Click the file selection button and select an index map image.

The uploaded image is displayed on the web page and sent to the Flask backend for automatic map frame detection.
![Image Upload](docs/system_img/02.png)

### Step 3. Check the Map Frame Detection Results

The backend uses OpenCV to detect rectangular map frames and extract their image coordinates.

The detected map frames are highlighted with red outlines on the original image, allowing users to visually check the detection results.

![Check Frame](docs/system_img/03.png)

### Step 4. Set Ground Control Points (GCPs)

Select three ground control points on the displayed image and enter the corresponding geographic coordinates for each point.

- X: Longitude
- Y: Latitude

Example:

| Control Point | Longitude (X) | Latitude (Y) |
|---|---:|---:|
| Point 1 | 108 | 22 |
| Point 2 | 112 | 22 |
| Point 3 | 110 | 18 |

The three control points must not be collinear.

![Set Point](docs/system_img/04.png)

### Step 5. Perform Affine Transformation

After setting the three control points, click the submit button to start the coordinate transformation.

The backend calculates the six affine transformation parameters using the corresponding image coordinates and geographic coordinates.

All detected map frame coordinates are then transformed from image coordinates into geographic coordinates.

![Set Point](docs/system_img/05.png)

### Step 6. Generate GeoJSON Data

The transformed map frames are converted into vector polygon data and returned in GeoJSON FeatureCollection format through the backend API.

The generated GeoJSON data can be used in GIS applications and other web mapping systems.

### Step 7. Visualize the Results on a Web Map

The generated GeoJSON data is displayed on an interactive web map using Leaflet.

Users can compare the transformed map frames with the geographic basemap and visually check their spatial alignment.

This workflow enables historical index map images to be converted into geographic vector data through a web-based interface.

![Results](docs/system_img/07.png)

### Docker Configuration

| Option | Description |
|---|---|
| `-it` | Run the container in interactive mode. |
| `--rm` | Automatically remove the container after it stops. |
| `-v` | Mount the local source directory into the container. |
| `-p 20000:20010` | Map host port 20000 to container port 20010. |

## Project Structure

```text
mapframeidentify/
├── image/
│   ├── Dockerfile
│   ├── src/
│   │   ├── static/
│   │   │   ├── uploads/
│   │   │   └── output/
│   │   └── ...
│   └── test_images/
│       └── sample_images/
├── cmd.sh
├── .gitignore
├── README.md
├── README.ja.md
└── README.zh-TW.md
```

*Note: The directory structure above is illustrative and may vary depending on the actual implementation.*

## Future Improvements

- Improve detection accuracy in maps with complex background features.
- Support colored grid frame boundaries.
- Extend detection to non-rectangular grid frames.
- Improve the reconstruction logic for missing or incomplete grid frames.
- Expand the range of historical map types that can be processed reliably.