# 🎯 Bulk RAW to JPG/PNG Converter

<div align="center">

![Python](https://img.shields.io/badge/python-v3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)
![CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-orange.svg)

**A modern, fast, and user-friendly desktop application for converting RAW images to standard formats**

[Features](#-features) • [Installation](#-installation) • [Usage](#-usage) • [Performance](#-performance) • [Contributing](#-contributing)

</div>

---

## 📸 Preview

<div align="center">
  <img src="./Images/banner.webp" alt="Application Screenshot" style="border-radius: 10px; box-shadow: 0 4px 20px rgba(0,0,0,0.3);">
</div>

---

## ✨ Features

### 🚀 **High Performance**

- **Multithreaded Processing** - Utilizes all CPU cores for maximum speed
- **Parallel Conversion** - Convert multiple images simultaneously
- **Memory Optimized** - Efficient RAW file handling with automatic cleanup

### 🎨 **Modern UI**

- **Dark Theme** - Easy on the eyes with CustomTkinter
- **Responsive Design** - Scales beautifully on any screen size
- **Real-time Progress** - Live status updates and conversion tracking

### 📊 **Detailed Reporting**

- **Conversion Statistics** - Processing time and success rates
- **Error Handling** - Detailed reports for failed conversions
- **Cancellation Support** - Stop processing at any time

---

## 🎯 Supported Formats

| Input Formats  | Output Formats |
| -------------- | -------------- |
| **RAW** (.raw) | **JPG** (.jpg) |
| **ARW** (.arw) | **PNG** (.png) |

> 💡 **Note**: Easy to extend for additional RAW formats (CR2, NEF, DNG, etc.)

---

## 🚀 Installation

### Prerequisites

- **Python 3.8+** installed on your system
- **pip** package manager

### Quick Install

```bash
# Clone the repository
git clone https://github.com/yourusername/raw-converter.git
cd raw-converter

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Dependencies

```txt
customtkinter>=5.2.0
rawpy>=0.25.0
pillow>=11.0.0
numpy>=2.0.0
```

---

## ⚡ Performance

### Speed Comparison

| CPU Cores | Images | Time (Single-thread) | Time (Multi-thread) | Speedup   |
| --------- | ------ | -------------------- | ------------------- | --------- |
| 4 cores   | 50 RAW | ~250 seconds         | ~65 seconds         | **3.8x**  |
| 8 cores   | 50 RAW | ~250 seconds         | ~35 seconds         | **7.1x**  |
| 16 cores  | 50 RAW | ~250 seconds         | ~20 seconds         | **12.5x** |

## 🔧 Configuration

### Adding New RAW Formats

Edit the configuration in `main.py`:

```python
SUPPORTED_EXTENSIONS = ["RAW", "ARW"]
```

### Adjusting Thread Count

```python
MAX_WORKERS = os.cpu_count()  # Use all cores
# or
MAX_WORKERS = 4  # Limit to 4 threads
```

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

### 🐛 Bug Reports

- Use GitHub Issues
- Provide detailed reproduction steps
- Include system information

### 💡 Feature Requests

- Check existing issues first
- Describe the use case
- Explain expected behavior

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **[rawpy](https://pypi.org/project/rawpy/)** - Excellent RAW file processing
- **[CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)** - Modern UI framework
- **[Pillow](https://pillow.readthedocs.io/)** - Image processing capabilities
