import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Calendar, Trophy, Target, Users, Plus, LogIn, LogOut, User, Activity, Award, Clock, CheckCircle } from 'lucide-react';
import './App.css';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL;

// Configure axios
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add request interceptor for auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

function App() {
  const [user, setUser] = useState(null);
  const [activeView, setActiveView] = useState('dashboard');
  const [loading, setLoading] = useState(true);
  const [challenges, setChallenges] = useState([]);
  const [dashboardStats, setDashboardStats] = useState(null);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      loadUser();
    } else {
      setLoading(false);
    }
  }, []);

  const loadUser = async () => {
    try {
      const response = await api.get('/api/auth/me');
      setUser(response.data);
      loadDashboardData();
    } catch (error) {
      localStorage.removeItem('token');
      setLoading(false);
    }
  };

  const loadDashboardData = async () => {
    try {
      const [statsResponse, challengesResponse] = await Promise.all([
        api.get('/api/dashboard/stats'),
        api.get('/api/challenges')
      ]);
      setDashboardStats(statsResponse.data);
      setChallenges(challengesResponse.data);
      setLoading(false);
    } catch (error) {
      console.error('Error loading dashboard data:', error);
      setLoading(false);
    }
  };

  const handleLogin = async (email, password) => {
    try {
      const response = await api.post('/api/auth/login', { email, password });
      localStorage.setItem('token', response.data.access_token);
      setUser(response.data.user);
      loadDashboardData();
      setActiveView('dashboard');
    } catch (error) {
      throw new Error(error.response?.data?.detail || 'Login failed');
    }
  };

  const handleRegister = async (email, password, name, role) => {
    try {
      await api.post('/api/auth/register', { email, password, name, role });
      await handleLogin(email, password);
    } catch (error) {
      throw new Error(error.response?.data?.detail || 'Registration failed');
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setUser(null);
    setActiveView('dashboard');
    setDashboardStats(null);
    setChallenges([]);
  };

  if (loading) {
    return (
      <div className="app-loading">
        <div className="loading-spinner"></div>
        <p>Loading FitCampus...</p>
      </div>
    );
  }

  return (
    <div className="app">
      <Header 
        user={user} 
        activeView={activeView} 
        setActiveView={setActiveView}
        onLogout={handleLogout}
      />
      
      <main className="main-content">
        {!user ? (
          <AuthView onLogin={handleLogin} onRegister={handleRegister} />
        ) : (
          <>
            {activeView === 'dashboard' && (
              <DashboardView 
                user={user} 
                stats={dashboardStats} 
                onRefresh={loadDashboardData}
              />
            )}
            {activeView === 'challenges' && (
              <ChallengesView 
                challenges={challenges} 
                user={user}
                onRefresh={loadDashboardData}
              />
            )}
            {activeView === 'progress' && (
              <ProgressView user={user} challenges={challenges} />
            )}
            {activeView === 'leaderboard' && (
              <LeaderboardView challenges={challenges} />
            )}
          </>
        )}
      </main>
    </div>
  );
}

// Header Component
function Header({ user, activeView, setActiveView, onLogout }) {
  return (
    <header className="app-header">
      <div className="header-content">
        <div className="logo">
          <Activity className="logo-icon" />
          <h1>FitCampus</h1>
        </div>
        
        {user && (
          <nav className="nav-menu">
            <button 
              className={`nav-item ${activeView === 'dashboard' ? 'active' : ''}`}
              onClick={() => setActiveView('dashboard')}
            >
              <User className="nav-icon" />
              Dashboard
            </button>
            <button 
              className={`nav-item ${activeView === 'challenges' ? 'active' : ''}`}
              onClick={() => setActiveView('challenges')}
            >
              <Target className="nav-icon" />
              Challenges
            </button>
            <button 
              className={`nav-item ${activeView === 'progress' ? 'active' : ''}`}
              onClick={() => setActiveView('progress')}
            >
              <Calendar className="nav-icon" />
              Progress
            </button>
            <button 
              className={`nav-item ${activeView === 'leaderboard' ? 'active' : ''}`}
              onClick={() => setActiveView('leaderboard')}
            >
              <Trophy className="nav-icon" />
              Leaderboard
            </button>
          </nav>
        )}
        
        <div className="header-actions">
          {user ? (
            <div className="user-menu">
              <span className="user-name">{user.name}</span>
              <span className="user-role">{user.role}</span>
              <button className="logout-btn" onClick={onLogout}>
                <LogOut className="icon" />
              </button>
            </div>
          ) : (
            <div className="auth-hint">
              <LogIn className="icon" />
              Sign in to start your fitness journey
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

// Auth View Component
function AuthView({ onLogin, onRegister }) {
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    name: '',
    role: 'student'
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      if (isLogin) {
        await onLogin(formData.email, formData.password);
      } else {
        await onRegister(formData.email, formData.password, formData.name, formData.role);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-view">
      <div className="auth-container">
        <div className="auth-header">
          <Activity className="auth-logo" />
          <h2>{isLogin ? 'Welcome Back' : 'Join FitCampus'}</h2>
          <p>{isLogin ? 'Sign in to continue your fitness journey' : 'Start your fitness journey today'}</p>
        </div>

        <form onSubmit={handleSubmit} className="auth-form">
          {!isLogin && (
            <div className="form-group">
              <label>Full Name</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                required
                placeholder="Enter your full name"
              />
            </div>
          )}

          <div className="form-group">
            <label>Email</label>
            <input
              type="email"
              value={formData.email}
              onChange={(e) => setFormData({ ...formData, email: e.target.value })}
              required
              placeholder="Enter your email"
            />
          </div>

          <div className="form-group">
            <label>Password</label>
            <input
              type="password"
              value={formData.password}
              onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              required
              placeholder="Enter your password"
            />
          </div>

          {!isLogin && (
            <div className="form-group">
              <label>Role</label>
              <select
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value })}
              >
                <option value="student">Student</option>
                <option value="trainer">Trainer</option>
              </select>
            </div>
          )}

          {error && <div className="error-message">{error}</div>}

          <button type="submit" className="auth-btn" disabled={loading}>
            {loading ? 'Loading...' : (isLogin ? 'Sign In' : 'Sign Up')}
          </button>
        </form>

        <div className="auth-switch">
          <p>
            {isLogin ? "Don't have an account? " : "Already have an account? "}
            <button 
              type="button"
              className="switch-btn"
              onClick={() => setIsLogin(!isLogin)}
            >
              {isLogin ? 'Sign Up' : 'Sign In'}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}

// Dashboard View Component
function DashboardView({ user, stats, onRefresh }) {
  return (
    <div className="dashboard-view">
      <div className="dashboard-header">
        <h2>Welcome back, {user.name}!</h2>
        <p>Here's your fitness progress overview</p>
      </div>

      {stats && (
        <div className="dashboard-content">
          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-icon">
                <Target />
              </div>
              <div className="stat-info">
                <h3>{stats.active_challenges.length}</h3>
                <p>Active Challenges</p>
              </div>
            </div>
            
            <div className="stat-card">
              <div className="stat-icon">
                <Activity />
              </div>
              <div className="stat-info">
                <h3>{stats.total_progress_entries}</h3>
                <p>Progress Entries</p>
              </div>
            </div>
            
            <div className="stat-card">
              <div className="stat-icon">
                <Award />
              </div>
              <div className="stat-info">
                <h3>{user.role}</h3>
                <p>Your Role</p>
              </div>
            </div>
          </div>

          <div className="active-challenges">
            <h3>Your Active Challenges</h3>
            {stats.active_challenges.length > 0 ? (
              <div className="challenges-grid">
                {stats.active_challenges.map((challenge) => (
                  <div key={challenge.challenge_id} className="challenge-card">
                    <div className="challenge-header">
                      <h4>{challenge.name}</h4>
                      <span className="challenge-type">{challenge.challenge_type}</span>
                    </div>
                    <div className="challenge-progress">
                      <div className="progress-bar">
                        <div 
                          className="progress-fill" 
                          style={{ width: `${challenge.completion_percentage}%` }}
                        ></div>
                      </div>
                      <div className="progress-text">
                        <span>{challenge.total_progress} / {challenge.goal_value}</span>
                        <span>{Math.round(challenge.completion_percentage)}%</span>
                      </div>
                    </div>
                    <div className="challenge-footer">
                      <Clock className="icon" />
                      <span>Ends {new Date(challenge.end_date).toLocaleDateString()}</span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-state">
                <Target className="empty-icon" />
                <p>No active challenges yet. Join a challenge to get started!</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// Challenges View Component
function ChallengesView({ challenges, user, onRefresh }) {
  const [showCreateForm, setShowCreateForm] = useState(false);

  return (
    <div className="challenges-view">
      <div className="challenges-header">
        <h2>Fitness Challenges</h2>
        <button 
          className="create-btn"
          onClick={() => setShowCreateForm(true)}
        >
          <Plus className="icon" />
          Create Challenge
        </button>
      </div>

      <div className="challenges-grid">
        {challenges.map((challenge) => (
          <ChallengeCard key={challenge.challenge_id} challenge={challenge} />
        ))}
      </div>

      {challenges.length === 0 && (
        <div className="empty-state">
          <Target className="empty-icon" />
          <p>No challenges available yet. Be the first to create one!</p>
        </div>
      )}

      {showCreateForm && (
        <CreateChallengeModal 
          onClose={() => setShowCreateForm(false)}
          onSuccess={() => {
            setShowCreateForm(false);
            onRefresh();
          }}
        />
      )}
    </div>
  );
}

// Challenge Card Component
function ChallengeCard({ challenge }) {
  const isActive = new Date() >= new Date(challenge.start_date) && new Date() <= new Date(challenge.end_date);
  
  return (
    <div className={`challenge-card ${isActive ? 'active' : 'inactive'}`}>
      <div className="challenge-header">
        <h3>{challenge.name}</h3>
        <span className={`challenge-status ${isActive ? 'active' : 'inactive'}`}>
          {isActive ? 'Active' : 'Inactive'}
        </span>
      </div>
      
      <p className="challenge-description">{challenge.description}</p>
      
      <div className="challenge-details">
        <div className="detail">
          <strong>Type:</strong> {challenge.challenge_type}
        </div>
        <div className="detail">
          <strong>Goal:</strong> {challenge.goal_value} {challenge.goal_unit}
        </div>
        <div className="detail">
          <strong>Duration:</strong> {new Date(challenge.start_date).toLocaleDateString()} - {new Date(challenge.end_date).toLocaleDateString()}
        </div>
        <div className="detail">
          <Users className="icon" />
          <strong>{challenge.participants_count}</strong> participants
        </div>
      </div>
    </div>
  );
}

// Progress View Component
function ProgressView({ user, challenges }) {
  const [selectedChallenge, setSelectedChallenge] = useState('');
  const [progressEntries, setProgressEntries] = useState([]);
  const [showLogForm, setShowLogForm] = useState(false);

  const loadProgress = async (challengeId) => {
    if (!challengeId) return;
    
    try {
      const response = await api.get(`/api/progress/${challengeId}`);
      setProgressEntries(response.data);
    } catch (error) {
      console.error('Error loading progress:', error);
    }
  };

  useEffect(() => {
    if (selectedChallenge) {
      loadProgress(selectedChallenge);
    }
  }, [selectedChallenge]);

  return (
    <div className="progress-view">
      <div className="progress-header">
        <h2>Track Your Progress</h2>
        <button 
          className="log-btn"
          onClick={() => setShowLogForm(true)}
          disabled={!selectedChallenge}
        >
          <Plus className="icon" />
          Log Progress
        </button>
      </div>

      <div className="challenge-selector">
        <select 
          value={selectedChallenge}
          onChange={(e) => setSelectedChallenge(e.target.value)}
        >
          <option value="">Select a challenge</option>
          {challenges.map((challenge) => (
            <option key={challenge.challenge_id} value={challenge.challenge_id}>
              {challenge.name}
            </option>
          ))}
        </select>
      </div>

      {selectedChallenge && (
        <div className="progress-content">
          <div className="progress-entries">
            {progressEntries.map((entry) => (
              <div key={entry.progress_id} className="progress-entry">
                <div className="entry-date">
                  {new Date(entry.date).toLocaleDateString()}
                </div>
                <div className="entry-value">
                  {entry.value}
                </div>
                {entry.notes && (
                  <div className="entry-notes">{entry.notes}</div>
                )}
              </div>
            ))}
          </div>

          {progressEntries.length === 0 && (
            <div className="empty-state">
              <Calendar className="empty-icon" />
              <p>No progress entries yet. Start logging your progress!</p>
            </div>
          )}
        </div>
      )}

      {showLogForm && selectedChallenge && (
        <LogProgressModal 
          challengeId={selectedChallenge}
          onClose={() => setShowLogForm(false)}
          onSuccess={() => {
            setShowLogForm(false);
            loadProgress(selectedChallenge);
          }}
        />
      )}
    </div>
  );
}

// Leaderboard View Component
function LeaderboardView({ challenges }) {
  const [selectedChallenge, setSelectedChallenge] = useState('');
  const [leaderboard, setLeaderboard] = useState([]);

  const loadLeaderboard = async (challengeId) => {
    if (!challengeId) return;
    
    try {
      const response = await api.get(`/api/leaderboard/${challengeId}`);
      setLeaderboard(response.data);
    } catch (error) {
      console.error('Error loading leaderboard:', error);
    }
  };

  useEffect(() => {
    if (selectedChallenge) {
      loadLeaderboard(selectedChallenge);
    }
  }, [selectedChallenge]);

  return (
    <div className="leaderboard-view">
      <div className="leaderboard-header">
        <h2>Leaderboard</h2>
        <Trophy className="header-icon" />
      </div>

      <div className="challenge-selector">
        <select 
          value={selectedChallenge}
          onChange={(e) => setSelectedChallenge(e.target.value)}
        >
          <option value="">Select a challenge</option>
          {challenges.map((challenge) => (
            <option key={challenge.challenge_id} value={challenge.challenge_id}>
              {challenge.name}
            </option>
          ))}
        </select>
      </div>

      {selectedChallenge && (
        <div className="leaderboard-content">
          {leaderboard.map((entry, index) => (
            <div key={entry.user_id} className={`leaderboard-entry rank-${Math.min(entry.rank, 3)}`}>
              <div className="rank">#{entry.rank}</div>
              <div className="user-info">
                <h4>{entry.name}</h4>
                <div className="badges">
                  {entry.badges.map((badge) => (
                    <span key={badge} className="badge">{badge}</span>
                  ))}
                </div>
              </div>
              <div className="progress-info">
                <div className="total-progress">{entry.total_progress}</div>
                <div className="completion">{Math.round(entry.completion_percentage)}%</div>
              </div>
            </div>
          ))}

          {leaderboard.length === 0 && (
            <div className="empty-state">
              <Trophy className="empty-icon" />
              <p>No participants yet. Be the first to join this challenge!</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// Create Challenge Modal Component
function CreateChallengeModal({ onClose, onSuccess }) {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    challenge_type: 'steps',
    goal_value: '',
    goal_unit: 'steps',
    start_date: '',
    end_date: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      await api.post('/api/challenges', {
        ...formData,
        goal_value: parseInt(formData.goal_value),
        start_date: new Date(formData.start_date).toISOString(),
        end_date: new Date(formData.end_date).toISOString()
      });
      onSuccess();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create challenge');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay">
      <div className="modal">
        <div className="modal-header">
          <h3>Create New Challenge</h3>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>

        <form onSubmit={handleSubmit} className="modal-form">
          <div className="form-group">
            <label>Challenge Name</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
            />
          </div>

          <div className="form-group">
            <label>Description</label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              required
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Type</label>
              <select
                value={formData.challenge_type}
                onChange={(e) => setFormData({ ...formData, challenge_type: e.target.value })}
              >
                <option value="steps">Steps</option>
                <option value="yoga">Yoga</option>
                <option value="workout">Workout</option>
              </select>
            </div>

            <div className="form-group">
              <label>Goal Value</label>
              <input
                type="number"
                value={formData.goal_value}
                onChange={(e) => setFormData({ ...formData, goal_value: e.target.value })}
                required
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Start Date</label>
              <input
                type="date"
                value={formData.start_date}
                onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
                required
              />
            </div>

            <div className="form-group">
              <label>End Date</label>
              <input
                type="date"
                value={formData.end_date}
                onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
                required
              />
            </div>
          </div>

          {error && <div className="error-message">{error}</div>}

          <div className="modal-actions">
            <button type="button" onClick={onClose} className="cancel-btn">
              Cancel
            </button>
            <button type="submit" disabled={loading} className="submit-btn">
              {loading ? 'Creating...' : 'Create Challenge'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// Log Progress Modal Component
function LogProgressModal({ challengeId, onClose, onSuccess }) {
  const [formData, setFormData] = useState({
    value: '',
    date: new Date().toISOString().split('T')[0],
    notes: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      await api.post('/api/progress', {
        challenge_id: challengeId,
        value: parseFloat(formData.value),
        date: new Date(formData.date).toISOString(),
        notes: formData.notes || null
      });
      onSuccess();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to log progress');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay">
      <div className="modal">
        <div className="modal-header">
          <h3>Log Progress</h3>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>

        <form onSubmit={handleSubmit} className="modal-form">
          <div className="form-group">
            <label>Progress Value</label>
            <input
              type="number"
              step="0.1"
              value={formData.value}
              onChange={(e) => setFormData({ ...formData, value: e.target.value })}
              required
            />
          </div>

          <div className="form-group">
            <label>Date</label>
            <input
              type="date"
              value={formData.date}
              onChange={(e) => setFormData({ ...formData, date: e.target.value })}
              required
            />
          </div>

          <div className="form-group">
            <label>Notes (Optional)</label>
            <textarea
              value={formData.notes}
              onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
              placeholder="Add any notes about your progress..."
            />
          </div>

          {error && <div className="error-message">{error}</div>}

          <div className="modal-actions">
            <button type="button" onClick={onClose} className="cancel-btn">
              Cancel
            </button>
            <button type="submit" disabled={loading} className="submit-btn">
              {loading ? 'Logging...' : 'Log Progress'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default App;