// frontend/src/components/layout/Navbar.tsx
import { AppBar, Toolbar, Typography, Button, Box } from '@mui/material';
import AccountCircle from '@mui/icons-material/AccountCircle';
import LogoutIcon from '@mui/icons-material/Logout';
import { Link } from 'react-router-dom';
import { useAuthStore } from '../../state/store';

function Navbar() {
  const { isAuthenticated, user, logout } = useAuthStore();

  return (
    <AppBar position="fixed" sx={{ zIndex: (theme) => theme.zIndex.drawer + 1 }}>
      <Toolbar>
        <Typography variant="h6" noWrap component="div" sx={{ flexGrow: 1 }}>
          Expense Tracker
        </Typography>
        <Box sx={{ flexGrow: 1 }} />
        {isAuthenticated ? (
          <>
            <Button color="inherit" startIcon={<AccountCircle />}>
              {user?.email}
            </Button>
            <Button color="inherit" startIcon={<LogoutIcon />} onClick={logout}>
              Logout
            </Button>
          </>
        ) : (
          <Button color="inherit" component={Link} to="/login">
            Login
          </Button>
        )}
      </Toolbar>
    </AppBar>
  );
}

export default Navbar;

