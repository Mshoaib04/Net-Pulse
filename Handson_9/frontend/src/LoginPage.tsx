import { useState } from 'react'
import type { FormEvent } from 'react'
import { useAuth } from './auth'

export function LoginPage() {
  const { login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent) {
    event.preventDefault()
    setLoading(true); setError('')
    try { await login(username, password) }
    catch { setError('Unable to sign in. Check your credentials and connection.') }
    finally { setPassword(''); setLoading(false) }
  }

  return <main className="login-page"><section className="card login-card">
    <span className="eyebrow">NETWORK OPERATIONS</span><h1>NetPulse</h1>
    <p>Sign in to your network dashboard.</p>
    <form onSubmit={submit} className="login-form">
      <label>Username<input autoComplete="username" required maxLength={64} value={username} onChange={event => setUsername(event.target.value)} /></label>
      <label>Password<input type={visible ? 'text' : 'password'} autoComplete="current-password" required maxLength={1024} value={password} onChange={event => setPassword(event.target.value)} /></label>
      <button type="button" className="secondary" onClick={() => setVisible(!visible)}>{visible ? 'Hide password' : 'Show password'}</button>
      {error && <p className="error" role="alert">{error}</p>}
      <button disabled={loading}>{loading ? 'Signing in…' : 'Sign in'}</button>
    </form>
  </section></main>
}
