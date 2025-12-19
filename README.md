# Virtual 3D Try-On Platform

<p align="center">
  <img src="https://img.shields.io/badge/React-18.3-61DAFB?logo=react" alt="React"/>
  <img src="https://img.shields.io/badge/Django-5.0-092E20?logo=django" alt="Django"/>
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Three.js-WebGL-black?logo=three.js" alt="Three.js"/>
  <img src="https://img.shields.io/badge/PyTorch-2.5-EE4C2C?logo=pytorch" alt="PyTorch"/>
</p>

A cutting-edge virtual try-on platform that creates **3D avatars from 2D photos** for fashion e-commerce. Upload your photo, and see yourself in 3D to try on clothes virtually.

## 🎯 Features

### 3D Avatar Generation
- **Photo-to-3D**: Upload a front-facing photo and get a 3D avatar
- **Cylindrical Body Model**: Photo texture wrapped around body-shaped mesh
- **PIFuHD Integration**: Neural network for true 3D reconstruction (requires GPU)
- **Real-time Rotation**: Drag to view avatar from any angle

### Size Prediction
- **AI-powered**: Predict clothing sizes from body measurements
- **Body Measurements**: Height, chest, waist, hip input
- **Size Recommendations**: Get personalized size suggestions

### E-Commerce Integration
- **Product Catalog**: Browse fashion products
- **Virtual Try-On Widget**: Embed on any e-commerce site
- **Merchant Dashboard**: Analytics and product management

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React)                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ Widget Demo │  │  Dashboard  │  │  3D Avatar Viewer   │  │
│  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘  │
└─────────┼────────────────┼────────────────────┼─────────────┘
          │                │                    │
          ▼                ▼                    ▼
┌─────────────────────────────────────────────────────────────┐
│                 API Gateway (Django)                         │
│  ┌─────────┐  ┌──────────┐  ┌───────────┐  ┌────────────┐  │
│  │ Accounts│  │ Products │  │   TryOn   │  │ Dashboard  │  │
│  └────┬────┘  └────┬─────┘  └─────┬─────┘  └─────┬──────┘  │
└───────┼────────────┼──────────────┼──────────────┼──────────┘
        │            │              │              │
        ▼            ▼              ▼              ▼
┌─────────────────────────────────────────────────────────────┐
│              Microservices (FastAPI)                         │
│  ┌───────────────────────┐  ┌────────────────────────────┐  │
│  │    Size Predictor     │  │      Image Try-On          │  │
│  │  • Avatar Generation  │  │  • Virtual clothing overlay│  │
│  │  • PIFuHD / Cylinder  │  │  • Product visualization   │  │
│  └───────────────────────┘  └────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Node.js 18+
- PostgreSQL (or SQLite for development)
- CUDA GPU (optional, for PIFuHD)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/rjabhishek747474/Virtual3Dtryon.git
cd Virtual3Dtryon
```

2. **Backend Setup (Django)**
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

3. **Size Predictor Service (FastAPI)**
```bash
cd services/size-predictor
pip install -r requirements.txt
python -m uvicorn main:app --port 8002
```

4. **Frontend Setup (React)**
```bash
cd frontend
npm install
npm run dev
```

5. **Access the application**
- Frontend: http://localhost:5174
- Widget Demo: http://localhost:5174/widget-demo
- Django Admin: http://localhost:8000/admin
- Size API: http://localhost:8002/docs

## 📁 Project Structure

```
Virtual3Dtryon/
├── backend/                    # Django API Gateway
│   ├── apps/
│   │   ├── accounts/          # User authentication
│   │   ├── products/          # Product catalog
│   │   ├── tryon/             # Try-on orchestration
│   │   └── dashboard/         # Analytics
│   └── matchfashion/          # Django settings
│
├── frontend/                   # React + TypeScript
│   ├── src/
│   │   ├── components/
│   │   │   ├── Avatar3DViewer.tsx  # Three.js 3D viewer
│   │   │   ├── ImageUpload.tsx     # Photo upload
│   │   │   └── ui/                 # Shadcn components
│   │   ├── pages/
│   │   │   ├── WidgetDemo.tsx      # Try-on demo
│   │   │   └── auth/               # Login/Register
│   │   └── lib/
│   │       └── api.ts              # API client
│   └── package.json
│
├── services/
│   └── size-predictor/         # FastAPI microservice
│       ├── main.py             # API endpoints
│       ├── face_reconstructor.py  # 3D avatar generation
│       ├── pifuhd_runner.py    # PIFuHD subprocess
│       ├── avatar_generator.py # SMPL-X/parametric models
│       └── models/
│           └── pifuhd/         # PIFuHD neural network
│
└── README.md
```

## 🎨 3D Avatar Technology

### Method 1: Cylindrical Model (Fast - 5 seconds)
- Photo wrapped around body-shaped cylinder
- Works from all angles (front, side, back)
- Uses GrabCut for background removal
- Proportioned by body measurements

### Method 2: PIFuHD (True 3D - requires GPU)
- Neural network reconstructs 3D geometry from photo
- Creates actual 3D mesh of the person
- Requires 12GB+ GPU VRAM for real-time
- Runs as isolated subprocess

## 🔧 Configuration

### Environment Variables

**Backend (.env)**
```env
SECRET_KEY=your-secret-key
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
```

**Frontend (.env)**
```env
VITE_API_URL=http://localhost:8000/api/v1
VITE_AVATAR_API_URL=http://localhost:8002
```

## 📸 Screenshots

| Photo Upload | 3D Avatar | Rotation |
|--------------|-----------|----------|
| Upload your photo | See yourself in 3D | View from any angle |

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Shadcn/ui |
| 3D Rendering | Three.js, WebGL, GLB format |
| Backend | Django 5.0, Django REST Framework |
| Microservices | FastAPI, Python 3.12 |
| 3D Generation | Trimesh, OpenCV, PIFuHD (PyTorch) |
| Database | PostgreSQL / SQLite |
| Auth | JWT (SimpleJWT) |

## 📜 API Endpoints

### Avatar Generation
```
POST /generate-avatar
{
  "height_cm": 170,
  "chest_cm": 96,
  "waist_cm": 80,
  "hip_cm": 98,
  "photo_base64": "..."
}
```

### Size Prediction
```
POST /predict-size
{
  "height_cm": 170,
  "chest_cm": 96,
  "waist_cm": 80,
  "hip_cm": 98
}
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License.

## 👤 Author

**Abhishek RJ**
- GitHub: [@rjabhishek747474](https://github.com/rjabhishek747474)

---

<p align="center">
  Made with ❤️ for the future of fashion e-commerce
</p>
