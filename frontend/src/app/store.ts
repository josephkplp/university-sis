/** The Redux store: auth state plus the RTK Query cache. */
import { configureStore } from "@reduxjs/toolkit";
import { api } from "../api/api";
import auth from "./authSlice";

export const store = configureStore({
  reducer: { auth, [api.reducerPath]: api.reducer },
  middleware: (getDefault) => getDefault().concat(api.middleware),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
