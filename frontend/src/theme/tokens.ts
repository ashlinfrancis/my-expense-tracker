// src/theme/tokens.js

// Color Palette (example - adapt to your specific M3 color scheme)
export const primary = {
  100: '#E8EAF6', // Light Blue Indigo
  200: '#C5CAE9',
  300: '#9FA8DA',
  400: '#7986CB',
  500: '#5C6BC0', // Indigo 500
  600: '#3F51B5',
  700: '#303F9F',
  800: '#283593',
  900: '#1A237E',
};

export const secondary = {
  100: '#FCE4EC', // Light Pink
  200: '#F8BBD0',
  300: '#F48FB1',
  400: '#F06292',
  500: '#EC407A', // Pink 500
  600: '#E91E63',
  700: '#D81B60',
  800: '#C2185B',
  900: '#AD1457',
};

export const neutral = {
  100: '#F5F5F5', // Grey 100
  200: '#EEEEEE',
  300: '#E0E0E0',
  400: '#BDBDBD',
  500: '#9E9E9E', // Grey 500
  600: '#757575',
  700: '#616161',
  800: '#424242',
  900: '#212121',
};

// Typography Scales (example - adapt to M3 guidelines)
export const typography = {
  fontFamily: ['Roboto', 'sans-serif'].join(','),
  h1: {
    fontSize: '5rem', // Display Large
    fontWeight: 400,
    lineHeight: 1.15,
  },
  h2: {
    fontSize: '3.5rem', // Display Medium
    fontWeight: 400,
    lineHeight: 1.2,
  },
  h3: {
    fontSize: '2.5rem', // Display Small
    fontWeight: 400,
    lineHeight: 1.25,
  },
  h4: {
    fontSize: '1.75rem', // Headline Large
    fontWeight: 500,
    lineHeight: 1.3,
  },
  h5: {
    fontSize: '1.5rem', // Headline Medium
    fontWeight: 500,
    lineHeight: 1.35,
  },
  h6: {
    fontSize: '1.25rem', // Headline Small
    fontWeight: 500,
    lineHeight: 1.4,
  },
  body1: {
    fontSize: '1rem', // Body Large
    fontWeight: 400,
    lineHeight: 1.5,
  },
  body2: {
    fontSize: '0.875rem', // Body Medium
    fontWeight: 400,
    lineHeight: 1.4,
  },
  button: {
    fontSize: '0.875rem', // Label Large
    fontWeight: 500,
    textTransform: 'none',
  },
};

// Shape Definitions (example - adapt to M3 guidelines)
export const shape = {
  borderRadius: {
    extraSmall: 4,
    small: 8,
    medium: 12,
    large: 16,
    extraLarge: 28, // For rounded containers
    full: 9999, // For circular elements
  },
};

import type { PaletteMode } from '@mui/material';

// Utility function to get theme settings based on mode
export const themeSettings = (mode: PaletteMode) => {
  return {
    palette: {
      mode: mode,
      ...(mode === 'dark'
        ? {
            // palette values for dark mode
            primary: {
              main: primary[200], // Lighter primary for dark mode
            },
            secondary: {
              main: secondary[200], // Lighter secondary for dark mode
            },
            neutral: {
              dark: neutral[100],
              main: neutral[200],
              light: neutral[300],
            },
            background: {
              default: neutral[900], // Dark background
              paper: neutral[800],   // Slightly lighter paper for cards, etc.
            },
          }
        : {
            // palette values for light mode
            primary: {
              main: primary[700], // Darker primary for light mode
            },
            secondary: {
              main: secondary[700], // Darker secondary for light mode
            },
            neutral: {
              dark: neutral[700],
              main: neutral[500],
              light: neutral[300],
            },
            background: {
              default: neutral[100], // Light background
              paper: '#FFFFFF',    // White paper for cards, etc.
            },
          }),
    },
    typography: { ...typography },
    shape: {
        borderRadius: shape.borderRadius.small, // Default border radius
    },
    components: {
        MuiCard: {
            styleOverrides: {
                root: {
                    borderRadius: shape.borderRadius.large, // Expressive large border radius for cards
                    boxShadow: '0px 4px 20px rgba(0, 0, 0, 0.05)', // Subtle shadow
                },
            },
        },
        MuiButton: {
            styleOverrides: {
                root: {
                    borderRadius: shape.borderRadius.full, // Pill-shaped buttons
                    textTransform: 'none', // No uppercase
                },
            },
        },
        // Add more component overrides as needed for expressive style
    },
  };
};
