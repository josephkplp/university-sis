/**
 * Visual identity: a classic academic look (deep navy, antique gold, warm
 * paper background, serif headings) with modern spacing and rounded surfaces.
 * Mobile first: sizes are tuned for phones and scale up with breakpoints.
 */
import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
  palette: {
    primary: { main: "#1b2a4a", contrastText: "#ffffff" },
    secondary: { main: "#9a7421" },
    background: { default: "#f6f3ec", paper: "#ffffff" },
    text: { primary: "#1d2433", secondary: "#5b6475" },
    divider: "#e3ded2",
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily: '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif',
    h1: { fontFamily: '"Source Serif 4", Georgia, serif', fontWeight: 600 },
    h2: { fontFamily: '"Source Serif 4", Georgia, serif', fontWeight: 600 },
    h3: { fontFamily: '"Source Serif 4", Georgia, serif', fontWeight: 600 },
    h4: { fontFamily: '"Source Serif 4", Georgia, serif', fontWeight: 600, fontSize: "1.6rem" },
    h5: { fontFamily: '"Source Serif 4", Georgia, serif', fontWeight: 600 },
    h6: { fontFamily: '"Source Serif 4", Georgia, serif', fontWeight: 600 },
    button: { textTransform: "none", fontWeight: 600 },
  },
  components: {
    // Printing a document prints only the document (the dialog's #printable block).
    MuiCssBaseline: {
      styleOverrides: `@media print { body * { visibility: hidden; } #printable, #printable * { visibility: visible; } #printable { position: absolute; left: 0; top: 0; width: 100%; } }`,
    },
    MuiButton: { defaultProps: { disableElevation: true } },
    MuiCard: {
      defaultProps: { variant: "outlined" },
      styleOverrides: { root: { borderColor: "#e3ded2" } },
    },
    MuiTextField: { defaultProps: { size: "small", fullWidth: true } },
    MuiTableCell: { styleOverrides: { head: { fontWeight: 600, color: "#1b2a4a" } } },
  },
});
