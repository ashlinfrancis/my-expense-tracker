// frontend/src/pages/HistoricImport.tsx
import { useState, useEffect } from 'react';
import { Box, Typography, Button, CircularProgress, Alert, Snackbar, Select, MenuItem, FormControl, InputLabel, LinearProgress, List, ListItemText, FormControlLabel, Checkbox } from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import dayjs, { Dayjs } from 'dayjs';
import { useAuthStore, useLinkedAccountStore, useImportJobStore } from '../state/store';
import apiClient from '../api/client';

interface GmailAccount {
  id: number;
  email: string;
}

function HistoricImport() {
  const { isAuthenticated } = useAuthStore();
  const { linkedAccounts, fetchLinkedAccounts } = useLinkedAccountStore();
  const { importJobs, addImportJob, updateImportJobStatus } = useImportJobStore();

  const [selectedAccount, setSelectedAccount] = useState<GmailAccount | null>(null);
  const [startDate, setStartDate] = useState<Dayjs | null>(dayjs().subtract(1, 'year'));
  const [endDate, setEndDate] = useState<Dayjs | null>(dayjs());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [filterTransactionOnly, setFilterTransactionOnly] = useState(true);

  useEffect(() => {
    if (isAuthenticated && linkedAccounts.length === 0) {
      fetchLinkedAccounts();
    }
  }, [isAuthenticated, linkedAccounts.length, fetchLinkedAccounts]);

  useEffect(() => {
    if (linkedAccounts.length > 0 && !selectedAccount) {
      setSelectedAccount(linkedAccounts[0]);
    }
  }, [linkedAccounts, selectedAccount]);

  useEffect(() => {
    // Polling for import job statuses
    const interval = setInterval(() => {
      importJobs.forEach(async (job) => {
        if (job.status === 'pending' || job.status === 'in_progress') {
          try {
            const response = await apiClient.get(`/import/status/${job.id}`);
            const { status, processed_emails, total_emails, message } = response.data;
            updateImportJobStatus(job.id, status, processed_emails, total_emails, message);
          } catch (err) {
            console.error(`Failed to fetch status for job ${job.id}:`, err);
            updateImportJobStatus(job.id, 'failed', job.processed_emails, job.total_emails, 'Failed to fetch status');
          }
        }
      });
    }, 5000); // Poll every 5 seconds

    return () => clearInterval(interval);
  }, [importJobs, updateImportJobStatus]);

  const handleStartImport = async () => {
    if (!selectedAccount) {
      setError('Please select a Gmail account to import from.');
      return;
    }
    if (!startDate || !endDate) {
      setError('Please select both start and end dates.');
      return;
    }
    if (startDate.isAfter(endDate)) {
      setError('Start date cannot be after end date.');
      return;
    }

    setLoading(true);
    setError(null);
    setSuccessMessage(null);

    try {
      const response = await apiClient.post(
        `/import/historic?gmail_account_id=${selectedAccount.id}&transaction_only=${filterTransactionOnly}`,
        {
          start_date: startDate.format('YYYY-MM-DD'),
          end_date: endDate.format('YYYY-MM-DD'),
        }
      );
      addImportJob(response.data);
      setSuccessMessage(`Import job started for ${selectedAccount.email}! Job ID: ${response.data.id}`);
    } catch (err: any) {
      console.error('Failed to start historic import:', err);
      setError(err.response?.data?.detail || 'Failed to start historic import.');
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
        Historic Import
      </Typography>
      <Typography variant="body1">
        Import your old emails to track expenses.
      </Typography>

      <Box sx={{ mt: 4, display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 400 }}>
        <FormControl fullWidth>
          <InputLabel id="gmail-account-select-label">Gmail Account</InputLabel>
          <Select
            labelId="gmail-account-select-label"
            value={selectedAccount?.id || ''}
            label="Gmail Account"
            onChange={(e) =>
              setSelectedAccount(linkedAccounts.find((acc) => acc.id === e.target.value) || null)
            }
            disabled={linkedAccounts.length === 0}
          >
            {linkedAccounts.map((account) => (
              <MenuItem key={account.id} value={account.id}>
                {account.email}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        <DatePicker
          label="Start Date"
          value={startDate}
          onChange={(newValue) => setStartDate(newValue)}
          slotProps={{ textField: { fullWidth: true } }}
        />
        <DatePicker
          label="End Date"
          value={endDate}
          onChange={(newValue) => setEndDate(newValue)}
          slotProps={{ textField: { fullWidth: true } }}
        />
        <FormControlLabel
          control={
            <Checkbox
              checked={filterTransactionOnly}
              onChange={(e) => setFilterTransactionOnly(e.target.checked)}
            />
          }
          label="Only import emails with 'purchases' label (faster)"
        />
        <Button
          variant="contained"
          color="primary"
          onClick={handleStartImport}
          disabled={loading || !selectedAccount || !startDate || !endDate}
          startIcon={loading ? <CircularProgress size={20} color="inherit" /> : null}
        >
          {loading ? 'Starting Import...' : 'Start Historic Import'}
        </Button>
      </Box>

      <Box sx={{ mt: 4 }}>
        <Typography variant="h5" component="h2" gutterBottom>
          Active Import Jobs
        </Typography>
        {importJobs.length === 0 && <Typography>No active import jobs.</Typography>}
        <List>
          {importJobs.map((job) => (
            <Box key={job.id} sx={{ mb: 2, p: 2, border: '1px solid #ccc', borderRadius: 1 }}>
              <ListItemText
                primary={`Job ID: ${job.id} - Account: ${linkedAccounts.find(acc => acc.id === job.gmail_account_id)?.email || 'N/A'}`}
                secondary={`Status: ${job.status} - Progress: ${job.processed_emails}/${job.total_emails} (${job.progress ? job.progress.toFixed(2) : 0}%)`}
              />
              <LinearProgress variant="determinate" value={job.progress || 0} sx={{ mt: 1 }} />
              {job.message && <Typography variant="caption" color="error">{job.message}</Typography>}
            </Box>
          ))}
        </List>
      </Box>

      <Snackbar open={!!error || !!successMessage} autoHideDuration={6000} onClose={handleCloseSnackbar}>
        <Alert onClose={handleCloseSnackbar} severity={error ? 'error' : 'success'} sx={{ width: '100%' }}>
          {error || successMessage}
        </Alert>
      </Snackbar>
    </Box>
  );
}

export default HistoricImport;