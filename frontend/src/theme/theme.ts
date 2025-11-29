// src/theme/theme.js
import { createTheme, type PaletteMode } from '@mui/material/styles';
import { themeSettings } from './tokens';

// Function to create a theme based on mode (light/dark)
export const getTheme = (mode: PaletteMode) => createTheme(themeSettings(mode));

// Example of a light theme
export const lightTheme = getTheme('light');

// Example of a dark theme
export const darkTheme = getTheme('dark');

// You can export a single theme or a function to switch themes based on app state
export default lightTheme;