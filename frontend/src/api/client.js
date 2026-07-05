import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

// Stats
export const getStats = () => api.get('/stats').then(r => r.data)
export const getShowStats = () => api.get('/stats/shows').then(r => r.data)
export const getMovieStats = () => api.get('/stats/movies').then(r => r.data)

// Shows
export const getShows = (params) => api.get('/shows', { params }).then(r => r.data)
export const getShow = (id) => api.get(`/shows/${id}`).then(r => r.data)
export const getSeasonEpisodes = (showId, seasonNum) => api.get(`/shows/${showId}/seasons/${seasonNum}`).then(r => r.data)
export const toggleFollow = (showId) => api.put(`/shows/${showId}/follow`).then(r => r.data)
export const getNextEpisodes = () => api.get('/shows/next-episodes').then(r => r.data)
export const getUpcomingEpisodes = () => api.get('/shows/upcoming-episodes').then(r => r.data)
export const toggleFavoriteShow = (id) => api.put(`/shows/${id}/favorite`).then(r => r.data)
export const setShowStatus = (id, status) => api.put(`/shows/${id}/status`, { status }).then(r => r.data)

// Movies
export const getMovies = (params) => api.get('/movies', { params }).then(r => r.data)
export const getMovie = (id) => api.get(`/movies/${id}`).then(r => r.data)
export const toggleFavoriteMovie = (id) => api.put(`/movies/${id}/favorite`).then(r => r.data)
export const setMovieStatus = (id, status) => api.put(`/movies/${id}/status`, { status }).then(r => r.data)

// Search
export const searchAll = (params) => api.get('/search', { params }).then(r => r.data)

// Watch
export const watchEpisode = (data) => api.post('/watch/episode', data).then(r => r.data)
export const unwatchEpisode = (episodeId) => api.delete(`/watch/episode/${episodeId}`).then(r => r.data)
export const watchMovie = (data) => api.post('/watch/movie', data).then(r => r.data)
export const unwatchMovie = (movieId) => api.delete(`/watch/movie/${movieId}`).then(r => r.data)
export const rateEpisode = (episodeId, data) => api.post(`/watch/episode/${episodeId}/rating`, data).then(r => r.data)
export const addEpisodeEmotion = (episodeId, data) => api.post(`/watch/episode/${episodeId}/emotion`, data).then(r => r.data)
export const rateMovie = (movieId, data) => api.post(`/watch/movie/${movieId}/rating`, data).then(r => r.data)
export const addMovieEmotion = (movieId, data) => api.post(`/watch/movie/${movieId}/emotion`, data).then(r => r.data)
export const addFromSearch = (data) => api.post('/watch/add-from-search', data).then(r => r.data)

// Dashboard
export const getRecentlyWatched = () => api.get('/dashboard/recently-watched').then(r => r.data)
export const getNotStarted = () => api.get('/dashboard/not-started').then(r => r.data)
export const getStoppedShows = () => api.get('/dashboard/stopped').then(r => r.data)
export const getMoviesToWatch = () => api.get('/dashboard/movies-to-watch').then(r => r.data)
export const getMoviesUpcoming = () => api.get('/dashboard/movies-upcoming').then(r => r.data)

// Discover
export const getTrending = (type) => api.get(`/discover/trending/${type}`).then(r => r.data)
export const getPopular = (type) => api.get(`/discover/popular/${type}`).then(r => r.data)

// Comments
export const getComments = (params) => api.get('/comments', { params }).then(r => r.data)
export const createComment = (data) => api.post('/comments', data).then(r => r.data)
export const updateComment = (id, data) => api.put(`/comments/${id}`, data).then(r => r.data)
export const deleteComment = (id) => api.delete(`/comments/${id}`).then(r => r.data)

// Notifications
export const getNotifications = (params) => api.get('/notifications', { params }).then(r => r.data)
export const getUnreadCount = () => api.get('/notifications/unread-count').then(r => r.data)
export const markRead = (id) => api.put(`/notifications/${id}/read`).then(r => r.data)
export const markAllRead = () => api.put('/notifications/read-all').then(r => r.data)

// People
export const getPerson = (id) => api.get(`/people/${id}`).then(r => r.data)

// Config
export const getConfig = () => api.get('/config').then(r => r.data)
export const updateConfig = (data) => api.post('/config', data).then(r => r.data)
export const refreshMetadata = () => api.post('/config/refresh-metadata').then(r => r.data)
export const getRefreshProgress = () => api.get('/config/refresh-progress').then(r => r.data)

export default api
