# 🌍 AI Trip Planner Agent

A sophisticated AI-powered trip planning application that leverages multiple intelligent agents to create, optimize, and manage travel itineraries. This project demonstrates advanced AI orchestration, real-time data integration, and comprehensive travel planning capabilities.

## 🚀 Features

### 🤖 Multi-Agent AI System
- **Planner Agent**: Creates detailed itineraries based on preferences
- **Feasibility Agent**: Validates travel plans for practicality
- **Booking Agent**: Handles reservations and confirmations
- **Monitor Agent**: Tracks real-time changes and disruptions
- **Audit Agent**: Ensures compliance and quality control
- **Personalization Agent**: Learns and adapts to user preferences

### 🌐 External Service Integrations
- **Flight Data**: Amadeus API & AviationStack for real-time flight information
- **Weather**: OpenWeather API for accurate forecasts
- **Maps & Routing**: OpenRouteService for optimal travel routes
- **Attractions**: GetYourGuide API for activities and tours
- **Payments**: Stripe integration for secure transactions
- **Notifications**: Twilio for SMS alerts and email notifications

### 💻 Modern Tech Stack
- **Backend**: FastAPI with Python 3.10+
- **Frontend**: Next.js 14 with TypeScript
- **Database**: SQLite/PostgreSQL with SQLAlchemy ORM
- **Vector DB**: ChromaDB for AI embeddings
- **AI**: OpenAI GPT-4 for intelligent planning
- **Styling**: Tailwind CSS for modern UI

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend API   │    │  External APIs  │
│   (Next.js)     │◄──►│   (FastAPI)     │◄──►│  (Travel Data)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  AI Orchestrator │
                    │                 │
                    │  ┌─────────────┐│
                    │  │   6 Agents  ││
                    │  │             ││
                    │  └─────────────┘│
                    └─────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │   Databases     │
                    │ SQLite/Postgres │
                    │   ChromaDB      │
                    └─────────────────┘
```

## 🚦 Current Status

**✅ Fully Functional Prototype**

This project is currently running in **mock data mode**, making it perfect for:
- **Portfolio demonstrations**
- **Technical showcases**
- **Development and testing**
- **Educational purposes**

All features work end-to-end with realistic mock data. To use real data, simply add your API keys to the environment configuration.

## 🛠️ Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Git

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/trip-planner-agent.git
cd trip-planner-agent
```

### 2. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env with your API keys (optional - works with mock data)

# Start the backend server
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

### 4. Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 🔧 Configuration

### Environment Variables

Copy `backend/.env.example` to `backend/.env` and configure:

```env
# Essential for AI features
OPENAI_API_KEY=your_openai_api_key

# Optional - for real data (works without these)
AMADEUS_API_KEY=your_amadeus_key
OPENWEATHER_API_KEY=your_weather_key
STRIPE_SECRET_KEY=your_stripe_key
# ... other API keys
```

**Note**: The application works perfectly without external API keys using mock data.

## 🎯 Key Capabilities

### 1. Intelligent Trip Planning
- Multi-destination itinerary creation
- Budget optimization
- Preference-based recommendations
- Real-time feasibility checking

### 2. Dynamic Monitoring
- Flight delay notifications
- Weather alerts
- Alternative route suggestions
- Automatic rebooking options

### 3. Comprehensive Booking
- Flight reservations
- Hotel bookings
- Activity scheduling
- Payment processing

### 4. Personalization
- Learning user preferences
- Adaptive recommendations
- Historical trip analysis
- Custom travel profiles

## 📊 API Endpoints

### Core Endpoints
- `POST /api/trips/plan` - Create new trip plan
- `GET /api/trips/{trip_id}` - Get trip details
- `POST /api/trips/{trip_id}/book` - Book trip components
- `GET /api/trips/{trip_id}/monitor` - Monitor trip status
- `GET /health` - System health check

### Agent Endpoints
- `POST /api/agents/planner/plan` - Direct planner access
- `POST /api/agents/feasibility/check` - Feasibility validation
- `POST /api/agents/booking/reserve` - Booking operations
- `GET /api/agents/monitor/status` - Real-time monitoring

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest tests/

# Frontend tests
cd frontend
npm test
```

## 🐳 Docker Deployment

```bash
# Development
docker-compose up -d

# Production
docker-compose -f docker-compose.prod.yml up -d
```

## 📁 Project Structure

```
trip-planner-agent/
├── backend/
│   ├── agents/           # AI agent implementations
│   ├── api/             # API route handlers
│   ├── database/        # Database models and connections
│   ├── services/        # External service integrations
│   ├── utils/           # Utility functions
│   └── main.py          # FastAPI application
├── frontend/
│   ├── app/             # Next.js app router
│   ├── components/      # React components
│   ├── lib/             # Utility libraries
│   └── types/           # TypeScript definitions
├── docker-compose.yml   # Development containers
└── README.md           # This file
```

## 🔒 Security Features

- JWT authentication
- API rate limiting
- Input validation and sanitization
- Secure payment processing
- Environment variable protection
- CORS configuration

## 🌟 Showcase Highlights

### For Developers
- **Clean Architecture**: Modular, scalable design
- **AI Integration**: Advanced LLM orchestration
- **Real-time Features**: WebSocket connections
- **Modern Stack**: Latest technologies and best practices

### For Businesses
- **Production Ready**: Comprehensive error handling
- **Scalable**: Microservices-ready architecture
- **Monitored**: Health checks and logging
- **Secure**: Enterprise-grade security measures

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for GPT-4 capabilities
- FastAPI for the excellent web framework
- Next.js for the modern frontend framework
- All the external API providers for travel data

## 📞 Contact

- **GitHub**: [@yourusername](https://github.com/yourusername)
- **Email**: your.email@example.com
- **LinkedIn**: [Your LinkedIn](https://linkedin.com/in/yourprofile)

---

⭐ **Star this repository if you found it helpful!** ⭐

*Built with ❤️ for the travel and AI community*