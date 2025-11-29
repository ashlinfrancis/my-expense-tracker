// frontend/src/pages/Transactions.tsx
import { useEffect, useState } from 'react';
import { Box, Typography, Paper, CircularProgress } from '@mui/material';
import { DataGrid, type GridColDef } from '@mui/x-data-grid';
import apiClient from '../api/client';
import dayjs from 'dayjs';

interface Transaction {
  id: number;
  amount: number;
  currency: string;
  merchant: string;
  category: string;
  transaction_date: string;
}

const getCurrencySymbol = (currency: string) => {
  switch (currency?.toUpperCase()) {
    case 'INR':
      return '₹';
    case 'USD':
      return '$';
    default:
      return currency || '$';
  }
};

function Transactions() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchTransactions = async () => {
      try {
        const response = await apiClient.get('/transactions');
        setTransactions(response.data);
      } catch (error) {
        console.error('Failed to fetch transactions:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchTransactions();
  }, []);

  const columns: GridColDef[] = [
    { field: 'id', headerName: 'ID', width: 70 },
    {
      field: 'transaction_date',
      headerName: 'Date',
      width: 130,
      valueFormatter: (value: any) => dayjs(value).format('YYYY-MM-DD')
    },
    { field: 'merchant', headerName: 'Merchant', width: 200 },
    { field: 'category', headerName: 'Category', width: 150 },
    {
      field: 'amount',
      headerName: 'Amount',
      width: 130,
      type: 'number',
      valueFormatter: (value: any, row: any) => {
        if (value == null) {
          return '';
        }
        const symbol = getCurrencySymbol(row.currency);
        return `${symbol}${Number(value).toFixed(2)}`;
      }
    },
    { field: 'currency', headerName: 'Currency', width: 90 },
  ];

  return (
    <Box sx={{ height: 600, width: '100%' }}>
      <Typography variant="h4" component="h1" gutterBottom>
        Transactions
      </Typography>
      <Paper sx={{ height: '100%', width: '100%', p: 2 }}>
        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
            <CircularProgress />
          </Box>
        ) : (
          <DataGrid
            rows={transactions}
            columns={columns}
            initialState={{
              pagination: {
                paginationModel: { page: 0, pageSize: 10 },
              },
            }}
            pageSizeOptions={[5, 10, 25]}
            checkboxSelection
            disableRowSelectionOnClick
          />
        )}
      </Paper>
    </Box>
  );
}

export default Transactions;