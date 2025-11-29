// frontend/src/pages/Settings.tsx
import { useEffect, useState } from 'react';
import { Box, Typography, Button, List, ListItem, ListItemText, Alert, Snackbar } from '@mui/material';
import { useAuthStore, useLinkedAccountStore } from '../state/store';
import apiClient from '../api/client';

function Settings() {
  const { isAuthenticated } = useAuthStore();
  const { linkedAccounts, setLinkedAccounts } = useLinkedAccountStore();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  useEffect(() => {
    if (isAuthenticated) {
      fetchLinkedAccounts();
    }
  }, [isAuthenticated]);

  const fetchLinkedAccounts = async () => {
    setLoading(true);
    try {
      const response = await apiClient.get('/config/accounts');
      setLinkedAccounts(response.data);
    } catch (err: any) {
      console.error('Failed to fetch linked accounts:', err);
      setError(err.response?.data?.detail || 'Failed to fetch linked accounts.');
    } finally {
      setLoading(false);
    }
  };

  const handleLinkGoogleAccount = async () => {
    if (!isAuthenticated) {
      setError('You must be logged in to link a Google account.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const response = await apiClient.get('/auth/google/start');
      const { authorization_url, state } = response.data;
      
      // Store state for verification after redirect (simple in-memory for now)
      // In a real app, this should be stored more securely (e.g., in session storage or server-side)
      localStorage.setItem('oauth_state', state);

      window.location.href = authorization_url; // Redirect to Google OAuth
    } catch (err: any) {
      console.error('Failed to initiate Google OAuth:', err);
      setError(err.response?.data?.detail || 'Failed to initiate Google OAuth.');
    } finally {
      setLoading(false);
    }
  };

  const handleCloseSnackbar = () => {
    setError(null);
    setSuccessMessage(null);
  };

  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Settings
      </Typography>

      <Typography variant="h5" component="h2" gutterBottom sx={{ mt: 4 }}>
        Linked Gmail Accounts
      </Typography>
      {loading && <Typography>Loading linked accounts...</Typography>}
      {linkedAccounts.length === 0 && !loading && (
        <Typography>No Gmail accounts linked yet.</Typography>
      )}
      {linkedAccounts.length > 0 && (
        <List>
          {linkedAccounts.map((account) => (
            <ListItem key={account.id}>
              <ListItemText primary={account.email} secondary={`ID: ${account.id}`} />
            </ListItem>
          ))}
        </List>
      )}
      <Button
        variant="contained"
        color="primary"
        onClick={handleLinkGoogleAccount}
        disabled={loading}
        sx={{ mt: 2 }}
      >
        {loading ? 'Linking...' : 'Link New Google Account'}
      </Button>

      <Box sx={{ mt: 4, p: 2, border: '1px solid #ddd', borderRadius: 2 }}>
        <Typography variant="h6" gutterBottom>
          Add Account Manually (IMAP/App Password)
        </Typography>
        <Typography variant="body2" color="textSecondary" sx={{ mb: 2 }}>
          Use this if you have an App Password enabled or want to use IMAP directly.
        </Typography>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const formData = new FormData(e.currentTarget);
            const email = formData.get('email') as string;
            const password = formData.get('password') as string;
            
            if (!email || !password) {
              setError('Please provide both email and password.');
              return;
            }
            
            setLoading(true);
            setError(null);
            apiClient.post('/config/accounts/manual', { email, password })
              .then((response) => {
                setSuccessMessage('Account added successfully!');
                setLinkedAccounts([...linkedAccounts, response.data]);
                (e.target as HTMLFormElement).reset();
              })
              .catch((err) => {
                console.error('Failed to add account:', err);
                setError(err.response?.data?.detail || 'Failed to add account.');
              })
              .finally(() => {
                setLoading(false);
              });
          }}
        >
          <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
            <input
              name="email"
              type="email"
              placeholder="Email Address"
              style={{ padding: '8px', flex: 1 }}
              required
            />
            <input
              name="password"
              type="password"
              placeholder="App Password"
              style={{ padding: '8px', flex: 1 }}
              required
            />
          </Box>
          <Button variant="outlined" type="submit" disabled={loading}>
            {loading ? 'Adding...' : 'Add Account'}
          </Button>
        </form>
      </Box>

      <Snackbar open={!!error || !!successMessage} autoHideDuration={6000} onClose={handleCloseSnackbar}>
        <Alert onClose={handleCloseSnackbar} severity={error ? 'error' : 'success'} sx={{ width: '100%' }}>
          {error || successMessage}
        </Alert>
      </Snackbar>
    </Box>
  );
}

export default Settings;