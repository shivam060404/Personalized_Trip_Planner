'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useMutation } from 'react-query';
import toast from 'react-hot-toast';
import { CalendarIcon, MapPinIcon, UserGroupIcon, CurrencyDollarIcon } from '@heroicons/react/24/outline';
import { planTrip } from '@/lib/api';
import { TripPlanRequest } from '@/types/trip';
import LoadingSpinner from '@/components/LoadingSpinner';
import TripResults from '@/components/TripResults';

interface FormData {
  destination: string;
  startDate: string;
  endDate: string;
  travelers: number;
  budget: number;
  preferences: string;
  travelStyle: string;
  accommodation: string;
}

export default function HomePage() {
  const [tripResult, setTripResult] = useState(null);
  const { register, handleSubmit, formState: { errors }, reset } = useForm<FormData>();

  const planTripMutation = useMutation(planTrip, {
    onSuccess: (data) => {
      setTripResult(data);
      toast.success('Trip planned successfully!');
    },
    onError: (error: any) => {
      toast.error(error?.response?.data?.detail || 'Failed to plan trip');
    },
  });

  const onSubmit = (data: FormData) => {
    const request: TripPlanRequest = {
      destination: data.destination,
      start_date: data.startDate,
      end_date: data.endDate,
      travelers: data.travelers,
      budget: data.budget,
      preferences: data.preferences,
      travel_style: data.travelStyle,
      accommodation_type: data.accommodation,
    };
    planTripMutation.mutate(request);
  };

  const handleNewTrip = () => {
    setTripResult(null);
    reset();
  };

  if (tripResult) {
    return <TripResults trip={tripResult} onNewTrip={handleNewTrip} />;
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="text-center mb-12">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          Plan Your Perfect Trip with AI
        </h1>
        <p className="text-xl text-gray-600 max-w-2xl mx-auto">
          Let our intelligent agents create a personalized itinerary just for you.
          From flights to activities, we'll handle everything.
        </p>
      </div>

      <div className="card max-w-2xl mx-auto">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
          {/* Destination */}
          <div>
            <label className="label">
              <MapPinIcon className="w-5 h-5 inline mr-2" />
              Destination
            </label>
            <input
              type="text"
              {...register('destination', { required: 'Destination is required' })}
              className="input-field"
              placeholder="e.g., Paris, France"
            />
            {errors.destination && (
              <p className="mt-1 text-sm text-red-600">{errors.destination.message}</p>
            )}
          </div>

          {/* Dates */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="label">
                <CalendarIcon className="w-5 h-5 inline mr-2" />
                Start Date
              </label>
              <input
                type="date"
                {...register('startDate', { required: 'Start date is required' })}
                className="input-field"
                min={new Date().toISOString().split('T')[0]}
              />
              {errors.startDate && (
                <p className="mt-1 text-sm text-red-600">{errors.startDate.message}</p>
              )}
            </div>
            <div>
              <label className="label">
                <CalendarIcon className="w-5 h-5 inline mr-2" />
                End Date
              </label>
              <input
                type="date"
                {...register('endDate', { required: 'End date is required' })}
                className="input-field"
                min={new Date().toISOString().split('T')[0]}
              />
              {errors.endDate && (
                <p className="mt-1 text-sm text-red-600">{errors.endDate.message}</p>
              )}
            </div>
          </div>

          {/* Travelers and Budget */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="label">
                <UserGroupIcon className="w-5 h-5 inline mr-2" />
                Number of Travelers
              </label>
              <select
                {...register('travelers', { required: 'Number of travelers is required' })}
                className="input-field"
              >
                <option value="">Select travelers</option>
                {[1, 2, 3, 4, 5, 6, 7, 8].map(num => (
                  <option key={num} value={num}>{num} {num === 1 ? 'person' : 'people'}</option>
                ))}
              </select>
              {errors.travelers && (
                <p className="mt-1 text-sm text-red-600">{errors.travelers.message}</p>
              )}
            </div>
            <div>
              <label className="label">
                <CurrencyDollarIcon className="w-5 h-5 inline mr-2" />
                Budget (USD)
              </label>
              <input
                type="number"
                {...register('budget', { required: 'Budget is required', min: 100 })}
                className="input-field"
                placeholder="e.g., 2000"
                min="100"
              />
              {errors.budget && (
                <p className="mt-1 text-sm text-red-600">{errors.budget.message}</p>
              )}
            </div>
          </div>

          {/* Travel Style */}
          <div>
            <label className="label">Travel Style</label>
            <select
              {...register('travelStyle', { required: 'Travel style is required' })}
              className="input-field"
            >
              <option value="">Select travel style</option>
              <option value="budget">Budget-friendly</option>
              <option value="comfort">Comfortable</option>
              <option value="luxury">Luxury</option>
              <option value="adventure">Adventure</option>
              <option value="cultural">Cultural</option>
              <option value="relaxation">Relaxation</option>
            </select>
            {errors.travelStyle && (
              <p className="mt-1 text-sm text-red-600">{errors.travelStyle.message}</p>
            )}
          </div>

          {/* Accommodation */}
          <div>
            <label className="label">Accommodation Preference</label>
            <select
              {...register('accommodation', { required: 'Accommodation preference is required' })}
              className="input-field"
            >
              <option value="">Select accommodation</option>
              <option value="hotel">Hotel</option>
              <option value="hostel">Hostel</option>
              <option value="apartment">Apartment/Airbnb</option>
              <option value="resort">Resort</option>
              <option value="boutique">Boutique Hotel</option>
            </select>
            {errors.accommodation && (
              <p className="mt-1 text-sm text-red-600">{errors.accommodation.message}</p>
            )}
          </div>

          {/* Preferences */}
          <div>
            <label className="label">Special Preferences (Optional)</label>
            <textarea
              {...register('preferences')}
              className="input-field"
              rows={3}
              placeholder="Any specific interests, dietary restrictions, accessibility needs, etc."
            />
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={planTripMutation.isLoading}
            className="w-full btn-primary flex items-center justify-center space-x-2 py-3"
          >
            {planTripMutation.isLoading ? (
              <>
                <LoadingSpinner size="sm" />
                <span>Planning your trip...</span>
              </>
            ) : (
              <span>Plan My Trip</span>
            )}
          </button>
        </form>
      </div>

      {/* Features Section */}
      <div className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-8">
        <div className="text-center">
          <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center mx-auto mb-4">
            <MapPinIcon className="w-6 h-6 text-primary-600" />
          </div>
          <h3 className="text-lg font-semibold text-gray-900 mb-2">Smart Recommendations</h3>
          <p className="text-gray-600">AI-powered suggestions based on your preferences and travel style.</p>
        </div>
        <div className="text-center">
          <div className="w-12 h-12 bg-secondary-100 rounded-lg flex items-center justify-center mx-auto mb-4">
            <CalendarIcon className="w-6 h-6 text-secondary-600" />
          </div>
          <h3 className="text-lg font-semibold text-gray-900 mb-2">Optimized Itinerary</h3>
          <p className="text-gray-600">Perfectly timed schedules that maximize your experience.</p>
        </div>
        <div className="text-center">
          <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center mx-auto mb-4">
            <CurrencyDollarIcon className="w-6 h-6 text-purple-600" />
          </div>
          <h3 className="text-lg font-semibold text-gray-900 mb-2">Budget Management</h3>
          <p className="text-gray-600">Stay within budget with intelligent cost optimization.</p>
        </div>
      </div>
    </div>
  );
}