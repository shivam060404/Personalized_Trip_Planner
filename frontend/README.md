# AI Trip Planner Frontend

A modern Next.js web application for the AI Trip Planner system, featuring intelligent trip planning, itinerary management, and system administration.

## Features

- **Trip Planning**: AI-powered trip planning with personalized recommendations
- **Itinerary Management**: View and manage detailed trip itineraries
- **Trip History**: Track all planned and completed trips
- **Admin Console**: Monitor system health and agent performance
- **Responsive Design**: Works seamlessly on desktop and mobile devices
- **Real-time Updates**: Live status updates and notifications

## Tech Stack

- **Framework**: Next.js 14 with App Router
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **State Management**: React Query + Zustand
- **Forms**: React Hook Form
- **Icons**: Heroicons
- **Notifications**: React Hot Toast
- **Date Handling**: date-fns
- **HTTP Client**: Axios

## Getting Started

### Prerequisites

- Node.js 18+ and npm
- Backend API running on `http://localhost:8000`

### Installation

1. **Install dependencies**:
   ```bash
   npm install
   ```

2. **Set up environment variables**:
   ```bash
   cp .env.example .env.local
   ```
   
   Edit `.env.local` and configure:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

3. **Start the development server**:
   ```bash
   npm run dev
   ```

4. **Open your browser**:
   Navigate to `http://localhost:3000`

### Build for Production

```bash
npm run build
npm start
```

## Project Structure

```
frontend/
├── app/                    # Next.js App Router pages
│   ├── layout.tsx         # Root layout
│   ├── page.tsx           # Home page (trip planning)
│   ├── trips/             # Trip management pages
│   ├── admin/             # Admin console
│   ├── globals.css        # Global styles
│   └── providers.tsx      # React Query provider
├── components/            # Reusable UI components
│   ├── LoadingSpinner.tsx
│   └── TripResults.tsx
├── lib/                   # Utility libraries
│   └── api.ts            # API client
├── types/                 # TypeScript type definitions
│   └── trip.ts
├── public/               # Static assets
└── package.json
```

## Key Components

### Trip Planning Form
- Destination selection
- Date range picker
- Traveler count and budget
- Travel style and preferences
- Accommodation preferences

### Trip Results
- Day-by-day itinerary
- Activity details and timing
- Cost breakdown
- Weather forecast
- AI recommendations

### Admin Console
- System health monitoring
- Agent performance metrics
- Activity logs
- Real-time status updates

## API Integration

The frontend communicates with the backend through RESTful APIs:

- `POST /plan-trip` - Create new trip plan
- `GET /trips` - Get user trips
- `GET /trips/{id}` - Get trip details
- `POST /bookings` - Create booking
- `GET /health` - System health check
- `GET /admin/metrics` - System metrics
- `GET /admin/logs` - Activity logs

## Styling

The application uses Tailwind CSS with a custom design system:

- **Primary Colors**: Blue palette for main actions
- **Secondary Colors**: Green palette for success states
- **Typography**: Inter font family
- **Components**: Custom button, card, and form styles
- **Responsive**: Mobile-first responsive design

## Development

### Code Style

- TypeScript for type safety
- ESLint for code linting
- Prettier for code formatting
- Consistent component structure

### State Management

- **React Query**: Server state management and caching
- **React Hook Form**: Form state management
- **Local State**: Component-level state with useState

### Error Handling

- API error interceptors
- User-friendly error messages
- Loading states for all async operations
- Retry mechanisms for failed requests

## Deployment

### Vercel (Recommended)

1. Connect your GitHub repository to Vercel
2. Set environment variables in Vercel dashboard
3. Deploy automatically on push to main branch

### Docker

```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "start"]
```

### Environment Variables

- `NEXT_PUBLIC_API_URL`: Backend API URL
- `NEXT_PUBLIC_ENABLE_BOOKING`: Enable booking features
- `NEXT_PUBLIC_ENABLE_ADMIN`: Enable admin console

## Contributing

1. Follow the existing code style and patterns
2. Add TypeScript types for all new components
3. Include error handling and loading states
4. Test on both desktop and mobile devices
5. Update documentation for new features

## License

This project is part of the AI Trip Planner system.