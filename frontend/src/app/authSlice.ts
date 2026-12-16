/** Sign-in state: tokens and the university key, kept in localStorage. */
import { createSlice, type PayloadAction } from "@reduxjs/toolkit";
import { config } from "../lib/config";

interface AuthState {
  access: string | null;
  refresh: string | null;
  university: string;
}

const KEY = "sis.auth";
const DEFAULT_UNIVERSITY = config.defaultUniversity;

/** Read saved state; storage can be unavailable (private mode), so never throw. */
function load(): AuthState {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    if (saved) return { university: DEFAULT_UNIVERSITY, ...saved };
  } catch {
    /* fall through to the default */
  }
  return { access: null, refresh: null, university: DEFAULT_UNIVERSITY };
}

function save(state: AuthState) {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch {
    /* ignore: the session just will not survive a reload */
  }
}

const slice = createSlice({
  name: "auth",
  initialState: load(),
  reducers: {
    signedIn(state, action: PayloadAction<{ access: string; refresh: string; university: string }>) {
      Object.assign(state, action.payload);
      save(state);
    },
    tokenRefreshed(state, action: PayloadAction<string>) {
      state.access = action.payload;
      save(state);
    },
    signedOut(state) {
      state.access = null;
      state.refresh = null;
      save(state);
    },
    /** Choose another university key (shared-address mode); signs out of the previous one. */
    universityChosen(state, action: PayloadAction<string>) {
      state.university = action.payload.trim().toLowerCase();
      state.access = null;
      state.refresh = null;
      save(state);
    },
  },
});

export const { signedIn, tokenRefreshed, signedOut, universityChosen } = slice.actions;
export default slice.reducer;
