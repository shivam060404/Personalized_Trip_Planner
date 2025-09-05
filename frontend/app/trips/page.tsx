'use client';

import { useState } from 'react';
import { useQuery } from 'react-query';
import { getUserTrips } from '@/lib/api';
import { Trip } from '@/types/trip';
import { CalendarIcon, MapPinIcon, CurrencyDollarIcon, EyeIcon } from '@heroicons/react/24/outline';
import { format } from 'date-fns';
import LoadingSpinner from '@/components/LoadingSpinner';
import Link from 'next/link';

const TripsPage = () => {
  const [filter, setFilter] = useState<'all' | 'upcoming' | 'past' | 'cancelled'>('all');

  const { data: trips, isLoading, error } = useQuery<Trip[]>('user-trips', getUserTrips);

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD'
    }).format(amount);
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'confirmed':
        return 'bg-green-100 text-green-800';
      case 'pending':
        return 'bg-yellow-100 text-yellow-800';
      case 'cancelled':
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const filteredTrips = trips?.filter(trip => {
    const now = new Date();
    const startDate = new Date(trip.start_date);
    const endDate = new Date(trip.end_date);

    switch (filter) {
      case 'upcoming':
        return startDate > now;
      case 'past':
        return endDate < now;
      case 'cancelled':
        return trip.status.toLowerCase() === 'cancelled';
      default:
        return true;
    }
  }) || [];

  if (isLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center justify-center h-64">
          <LoadingSpinner size="lg" />
          <span className="ml-3 text-lg text-gray-600">Loading your trips...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">Error Loading Trips</h2>
          <p className="text-gray-600">We couldn't load your trips. Please try again later.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">My Trips</h1>
        <p className="text-gray-600">Manage and view all your planned trips</p>
      </div>

      {/* Filter Tabs */}
      <div className="mb-6">
        <div className="border-b border-gray-200">
          <nav className="-mb-px flex space-x-8">
            {[
              { key: 'all', label: 'All Trips' },
              { key: 'upcoming', label: 'Upcoming' },
              { key: 'past', label: 'Past' },
              { key: 'cancelled', label: 'Cancelled' }
            ].map(tab => (
              <button
                key={tab.key}
                onClick={() => setFilter(tab.key as any)}
                className={`py-2 px-1 border-b-2 font-medium text-sm ${
                  filter === tab.key
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
      </div>

      {/* Trips Grid */}
      {filteredTrips.length === 0 ? (
        <div className="text-center py-12">
          <MapPinIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No trips found</h3>
          <p className="text-gray-600 mb-6">
            {filter === 'all' 
              ? "You haven't planned any trips yet." 
              : `No ${filter} trips found.`
            }
          </p>
          <Link href="/" className="btn-primary">
            Plan Your First Trip
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredTrips.map((trip) => (
            <div key={trip.id} className="card hover:shadow-lg transition-shadow duration-200">
              {/* Trip Header */}
              <div className="flex items-start justify-between mb-4">
                <div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-1">
                    {trip.destination}
                  </h3>
                  <div className="flex items-center text-sm text-gray-500">
                    <CalendarIcon className="w-4 h-4 mr-1" />
                    {format(new Date(trip.start_date), 'MMM d')} - {format(new Date(trip.end_date), 'MMM d, yyyy')}
                  </div>
                </div>
                <span className={`px-2 py-1 text-xs font-medium rounded-full ${getStatusColor(trip.status)}`}>
                  {trip.status}
                </span>
              </div>

              {/* Trip Details */}
              <div className="space-y-2 mb-4">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-600">Travelers:</span>
                  <span className="font-medium">{trip.travelers} {trip.travelers === 1 ? 'person' : 'people'}</span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-600">Budget:</span>
                  <span className="font-medium">{formatCurrency(trip.budget)}</span>
                </div>
                {trip.itinerary && (
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Days:</span>
                    <span className="font-medium">{trip.itinerary.days.length} days</span>
                  </div>
                )}
              </div>

              {/* Bookings Summary */}
              {trip.bookings && trip.bookings.length > 0 && (
                <div className="mb-4">
                  <div className="text-sm text-gray-600 mb-2">Bookings:</div>
                  <div className="flex flex-wrap gap-1">
                    {trip.bookings.map((booking, index) => (
                      <span
                        key={index}
                        className={`px-2 py-1 text-xs rounded ${getStatusColor(booking.status)}`}
                      >
                        {booking.items.length} item{booking.items.length !== 1 ? 's' : ''}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Actions */}
              <div className="flex space-x-2">
                <Link
                  href={`/trips/${trip.id}`}
                  className="flex-1 btn-outline flex items-center justify-center space-x-2"
                >
                  <EyeIcon className="w-4 h-4" />
                  <span>View Details</span>
                </Link>
                {trip.status.toLowerCase() !== 'cancelled' && (
                  <button className="btn-primary px-4">
                    Manage
                  </button>
                )}
              </div>

              {/* Trip Created Date */}
              <div className="mt-4 pt-4 border-t border-gray-200">
                <div className="text-xs text-gray-500">
                  Created {format(new Date(trip.created_at), 'MMM d, yyyy')}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Quick Actions */}
      <div className="mt-12 text-center">
        <Link href="/" className="btn-primary px-8 py-3">
          Plan New Trip
        </Link>
      </div>
    </div>
  );
};

export default TripsPage;