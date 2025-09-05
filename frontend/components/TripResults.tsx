'use client';

import { useState } from 'react';
import { TripPlanResponse } from '@/types/trip';
import { 
  CalendarIcon, 
  MapPinIcon, 
  ClockIcon, 
  CurrencyDollarIcon,
  StarIcon,
  CloudIcon,
  ArrowLeftIcon
} from '@heroicons/react/24/outline';
import { StarIcon as StarSolidIcon } from '@heroicons/react/24/solid';
import { format } from 'date-fns';

interface TripResultsProps {
  trip: TripPlanResponse;
  onNewTrip: () => void;
}

const TripResults: React.FC<TripResultsProps> = ({ trip, onNewTrip }) => {
  const [activeDay, setActiveDay] = useState(0);

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: trip.cost_breakdown.currency || 'USD'
    }).format(amount);
  };

  const formatTime = (timeString: string) => {
    return format(new Date(`2000-01-01T${timeString}`), 'h:mm a');
  };

  const renderStars = (rating: number) => {
    const stars = [];
    const fullStars = Math.floor(rating);
    const hasHalfStar = rating % 1 !== 0;

    for (let i = 0; i < fullStars; i++) {
      stars.push(<StarSolidIcon key={i} className="w-4 h-4 text-yellow-400" />);
    }

    if (hasHalfStar) {
      stars.push(<StarIcon key="half" className="w-4 h-4 text-yellow-400" />);
    }

    const remainingStars = 5 - Math.ceil(rating);
    for (let i = 0; i < remainingStars; i++) {
      stars.push(<StarIcon key={`empty-${i}`} className="w-4 h-4 text-gray-300" />);
    }

    return stars;
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <button
          onClick={onNewTrip}
          className="flex items-center text-primary-600 hover:text-primary-700 mb-4"
        >
          <ArrowLeftIcon className="w-5 h-5 mr-2" />
          Plan Another Trip
        </button>
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Your Trip to {trip.itinerary.days[0]?.activities[0]?.location.city}
        </h1>
        <p className="text-gray-600">
          {format(new Date(trip.itinerary.days[0]?.date), 'MMM d')} - {format(new Date(trip.itinerary.days[trip.itinerary.days.length - 1]?.date), 'MMM d, yyyy')}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        {/* Sidebar */}
        <div className="lg:col-span-1 space-y-6">
          {/* Cost Breakdown */}
          <div className="card">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Cost Breakdown</h3>
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="text-gray-600">Flights</span>
                <span className="font-medium">{formatCurrency(trip.cost_breakdown.flights)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Hotels</span>
                <span className="font-medium">{formatCurrency(trip.cost_breakdown.accommodations)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Activities</span>
                <span className="font-medium">{formatCurrency(trip.cost_breakdown.activities)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Meals</span>
                <span className="font-medium">{formatCurrency(trip.cost_breakdown.meals)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Transport</span>
                <span className="font-medium">{formatCurrency(trip.cost_breakdown.transportation)}</span>
              </div>
              <hr className="my-3" />
              <div className="flex justify-between text-lg font-semibold">
                <span>Total</span>
                <span className="text-primary-600">{formatCurrency(trip.cost_breakdown.total)}</span>
              </div>
            </div>
          </div>

          {/* Weather Forecast */}
          {trip.weather_forecast && trip.weather_forecast.length > 0 && (
            <div className="card">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Weather Forecast</h3>
              <div className="space-y-3">
                {trip.weather_forecast.slice(0, 5).map((weather, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <CloudIcon className="w-5 h-5 text-gray-400" />
                      <span className="text-sm text-gray-600">
                        {format(new Date(weather.date), 'MMM d')}
                      </span>
                    </div>
                    <div className="text-right">
                      <div className="text-sm font-medium">
                        {weather.temperature_high}°/{weather.temperature_low}°
                      </div>
                      <div className="text-xs text-gray-500">{weather.condition}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Recommendations */}
          {trip.recommendations && trip.recommendations.length > 0 && (
            <div className="card">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Recommendations</h3>
              <div className="space-y-4">
                {trip.recommendations.slice(0, 3).map((rec, index) => (
                  <div key={index} className="border-l-4 border-primary-200 pl-3">
                    <h4 className="font-medium text-gray-900">{rec.title}</h4>
                    <p className="text-sm text-gray-600 mt-1">{rec.description}</p>
                    {rec.cost && (
                      <p className="text-sm text-primary-600 mt-1">{formatCurrency(rec.cost)}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Main Content */}
        <div className="lg:col-span-3">
          {/* Day Navigation */}
          <div className="flex space-x-2 mb-6 overflow-x-auto">
            {trip.itinerary.days.map((day, index) => (
              <button
                key={index}
                onClick={() => setActiveDay(index)}
                className={`flex-shrink-0 px-4 py-2 rounded-lg font-medium transition-colors ${
                  activeDay === index
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                Day {day.day}
                <br />
                <span className="text-xs opacity-75">
                  {format(new Date(day.date), 'MMM d')}
                </span>
              </button>
            ))}
          </div>

          {/* Day Content */}
          {trip.itinerary.days[activeDay] && (
            <div className="space-y-6">
              <div className="card">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-xl font-semibold text-gray-900">
                    Day {trip.itinerary.days[activeDay].day} - {format(new Date(trip.itinerary.days[activeDay].date), 'EEEE, MMMM d')}
                  </h2>
                  <div className="text-sm text-gray-500">
                    Estimated cost: {formatCurrency(trip.itinerary.days[activeDay].estimated_cost)}
                  </div>
                </div>

                {/* Activities */}
                <div className="space-y-4">
                  {trip.itinerary.days[activeDay].activities.map((activity, index) => (
                    <div key={index} className="border border-gray-200 rounded-lg p-4">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <h3 className="font-semibold text-gray-900">{activity.name}</h3>
                          <p className="text-gray-600 mt-1">{activity.description}</p>
                          <div className="flex items-center space-x-4 mt-2 text-sm text-gray-500">
                            <div className="flex items-center">
                              <ClockIcon className="w-4 h-4 mr-1" />
                              {formatTime(activity.start_time)} - {formatTime(activity.end_time)}
                            </div>
                            <div className="flex items-center">
                              <MapPinIcon className="w-4 h-4 mr-1" />
                              {activity.location.name}
                            </div>
                            {activity.rating && (
                              <div className="flex items-center">
                                {renderStars(activity.rating)}
                                <span className="ml-1">({activity.rating})</span>
                              </div>
                            )}
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="font-semibold text-primary-600">
                            {formatCurrency(activity.cost)}
                          </div>
                          <div className="text-xs text-gray-500 mt-1">
                            {activity.category}
                          </div>
                        </div>
                      </div>
                      {activity.booking_required && (
                        <div className="mt-3 p-2 bg-yellow-50 border border-yellow-200 rounded text-sm text-yellow-800">
                          ⚠️ Booking required in advance
                        </div>
                      )}
                    </div>
                  ))}
                </div>

                {/* Meals */}
                {trip.itinerary.days[activeDay].meals && trip.itinerary.days[activeDay].meals.length > 0 && (
                  <div className="mt-6">
                    <h4 className="font-semibold text-gray-900 mb-3">Recommended Meals</h4>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {trip.itinerary.days[activeDay].meals.map((meal, index) => (
                        <div key={index} className="border border-gray-200 rounded-lg p-3">
                          <div className="flex justify-between items-start">
                            <div>
                              <h5 className="font-medium text-gray-900">{meal.restaurant}</h5>
                              <p className="text-sm text-gray-600">{meal.cuisine_type}</p>
                              <div className="flex items-center mt-1 text-sm text-gray-500">
                                <ClockIcon className="w-4 h-4 mr-1" />
                                {formatTime(meal.time)}
                              </div>
                            </div>
                            <div className="text-right">
                              <div className="font-medium text-primary-600">
                                {formatCurrency(meal.estimated_cost)}
                              </div>
                              {meal.rating && (
                                <div className="flex items-center mt-1">
                                  {renderStars(meal.rating)}
                                </div>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Book Trip Button */}
          <div className="mt-8 text-center">
            <button className="btn-primary px-8 py-3 text-lg">
              Book This Trip
            </button>
            <p className="text-sm text-gray-500 mt-2">
              You'll be able to customize and modify before final booking
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TripResults;