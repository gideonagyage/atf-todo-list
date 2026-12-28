import { useEffect, useState } from "react";
import { api } from "./api.ts";
import AuthForm from "./AuthForm.tsx";
import Lists from "./Lists.tsx";

interface MeResponse {
  email: string;
}

export default function App() {
  const [email, setEmail] = useState<string | null | undefined>(undefined); // undefined = still checking
  const [error, setError] = useState<string>("");

  const check = (): void => {
    api<MeResponse>("auth/me/")
      .then((d) => {
        setEmail(d.email);
        setError("");
      })
      .catch(() => setError("Cannot reach the server. Refresh to try again."));
  };

  useEffect(() => {
    check();
  }, []);

  async function logout(): Promise<void> {
    try {
      await api("auth/logout/", "POST");
      setEmail(null);
      check(); // fresh CSRF cookie for the next login
    } catch (e) {
      setError(e instanceof Error ? e.message : "Logout failed.");
    }
  }

  return (
    <main>
      <header>
        <h1>✓ Tick</h1>
        {email && (
          <button className="quiet" onClick={logout}>
            Log out
          </button>
        )}
      </header>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {email === undefined && !error && <p>Loading…</p>}
      {email === null && <AuthForm onDone={setEmail} />}
      {email && <Lists key={email} onSignedOut={() => setEmail(null)} />}
    </main>
  );
}
