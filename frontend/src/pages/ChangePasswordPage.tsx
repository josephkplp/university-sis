/** First sign-in with a one-time password: the person must choose their own before going on. */
import LockResetIcon from "@mui/icons-material/LockReset";
import { Alert, Box, Button, Card, CardContent, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { api, errorText, useChangePasswordMutation } from "../api/api";
import { signedOut } from "../app/authSlice";
import { useAppDispatch } from "../app/hooks";

export default function ChangePasswordPage() {
  const dispatch = useAppDispatch();
  const [form, setForm] = useState({ old: "", next: "", again: "" });
  const [problem, setProblem] = useState<string | null>(null);
  const [change, { isLoading }] = useChangePasswordMutation();

  const submit = async () => {
    if (form.next !== form.again) return setProblem("The two new passwords are different.");
    const res = await change({ old_password: form.old, new_password: form.next });
    if ("error" in res) return setProblem(errorText(res.error));
    dispatch(api.util.invalidateTags(["Me"]));
  };

  return (
    <Box sx={{ minHeight: "100vh", display: "grid", placeItems: "center", p: 2 }}>
      <Card sx={{ width: "100%", maxWidth: 420 }}><CardContent sx={{ p: { xs: 3, sm: 4 } }}>
        <LockResetIcon color="secondary" fontSize="large" />
        <Typography variant="h5" component="h1" sx={{ mt: 1 }}>Choose your own password</Typography>
        <Typography color="text.secondary" sx={{ mb: 3 }}>You signed in with a one-time password. Replace it to continue.</Typography>
        <Stack spacing={2}>
          {problem && <Alert severity="error">{problem}</Alert>}
          <TextField label="One-time password" type="password" value={form.old} onChange={(e) => setForm({ ...form, old: e.target.value })} />
          <TextField label="New password" type="password" autoComplete="new-password" value={form.next} onChange={(e) => setForm({ ...form, next: e.target.value })} helperText="At least 8 characters, not only numbers" />
          <TextField label="New password again" type="password" autoComplete="new-password" value={form.again} onChange={(e) => setForm({ ...form, again: e.target.value })} />
          <Button variant="contained" size="large" onClick={submit} disabled={isLoading}>Save and continue</Button>
          <Button onClick={() => dispatch(signedOut())}>Sign out</Button>
        </Stack>
      </CardContent></Card>
    </Box>
  );
}
