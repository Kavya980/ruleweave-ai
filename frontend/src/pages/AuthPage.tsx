
import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import {
  ArrowLeft, ArrowRight, Eye, EyeOff, LockKeyhole,
  Radar, ShieldCheck, Sparkles
} from 'lucide-react';
import { api } from '../lib/api';

type AuthMode = 'login' | 'register' | 'forgot';

export function AuthPage({ mode }: { mode: AuthMode }) {
  const [visible, setVisible] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [organization, setOrganization] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  const isLogin = mode === 'login';
  const isRegister = mode === 'register';

  const getError = (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const detail = error.response?.data?.detail;
      if (Array.isArray(detail)) {
        return detail.map((item: { msg?: string }) => item.msg).join(', ');
      }
      if (typeof detail === 'string') return detail;
      if (error.response?.status === 401) return 'Incorrect email or password.';
      if (error.response?.status === 409) return 'An account with this email may already exist.';
      if (!error.response) return 'Cannot connect to the backend. Check that it is running.';
      return `Request failed (${error.response.status}). Please try again.`;
    }
    return 'Something went wrong. Please try again.';
  };

  const login = async (userEmail: string, userPassword: string) => {
    const response = await api.post<{
      access_token: string;
      refresh_token: string;
      token_type: string;
    }>('/auth/login', {
      email: userEmail,
      password: userPassword
    });

    localStorage.setItem('rw_access_token', response.data.access_token);
    localStorage.setItem('rw_refresh_token', response.data.refresh_token);
  };

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setNotice('');

    if (mode === 'forgot') {
      setNotice('Password recovery is not configured on the backend yet.');
      return;
    }

    setBusy(true);
    const cleanEmail = email.trim().toLowerCase();

    try {
      if (isRegister) {
        await api.post('/auth/register', {
          email: cleanEmail,
          full_name: name.trim(),
          password,
          organization: organization.trim() || 'Personal workspace'
        });

        // Registration endpoint returns the user, not tokens.
        await login(cleanEmail, password);
      } else {
        await login(cleanEmail, password);
      }

      navigate('/app', { replace: true });
    } catch (error: unknown) {
      setNotice(getError(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-screen">
      <div className="auth-left">
        <Link to="/" className="auth-brand">
          <span className="brand-mark"><Radar size={20} /></span>
          <b>ruleweave<span>.ai</span></b>
        </Link>

        <div className="auth-art">
          <div className="auth-art-glow" />
          <div className="auth-art-orbit orbit-a" />
          <div className="auth-art-orbit orbit-b" />
          <div className="auth-art-core"><Radar size={54} /><span /></div>
          <div className="floating-card fc-one">
            <ShieldCheck size={16} />
            <span><b>Evidence verified</b><small>Official source matched</small></span>
          </div>
          <div className="floating-card fc-two">
            <Sparkles size={16} />
            <span><b>Policy intelligence</b><small>Signals, not noise</small></span>
          </div>
        </div>

        <div className="auth-left-copy">
          <div className="eyebrow">POLICY INTELLIGENCE, REIMAGINED</div>
          <h2>Clarity in a world<br />of constant change.</h2>
          <p>Monitor the rules that shape your world. Understand every amendment. Act with confidence.</p>
        </div>
        <div className="auth-left-footer">© 2026 RuleWeave AI <span>·</span> Built for informed decisions</div>
      </div>

      <div className="auth-right">
        <div className="auth-mobile-brand"><Radar size={19} /> ruleweave.ai</div>
        <div className="auth-form-wrap">
          <Link to="/" className="back-home"><ArrowLeft size={14} /> Back to website</Link>

          <div className="auth-form-heading">
            <div className="auth-icon"><LockKeyhole size={19} /></div>
            <div className="eyebrow">
              {isLogin ? 'WELCOME BACK' : isRegister ? 'GET STARTED' : 'ACCOUNT RECOVERY'}
            </div>
            <h1>
              {isLogin ? 'Sign in to your workspace' : isRegister ? 'Create your account' : 'Reset your password'}
            </h1>
            <p>
              {isLogin
                ? 'Your policy intelligence workspace is one step away.'
                : isRegister
                  ? 'Start building a clearer view of the policies that matter.'
                  : 'Enter your email and we’ll guide you through the reset process.'}
            </p>
          </div>

          <form onSubmit={submit} className="auth-form">
            {isRegister && (
              <>
                <label>FULL NAME
                  <input value={name} onChange={e => setName(e.target.value)} placeholder="Your name" required />
                </label>
                <label>ORGANIZATION
                  <input value={organization} onChange={e => setOrganization(e.target.value)} placeholder="Company or personal workspace" />
                </label>
              </>
            )}

            <label>EMAIL ADDRESS
              <input
                type="email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="you@company.com"
                required
              />
            </label>

            {mode !== 'forgot' && (
              <label>PASSWORD
                <div className="password-input">
                  <input
                    type={visible ? 'text' : 'password'}
                    value={password}
                    onChange={e => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    required
                    minLength={8}
                  />
                  <button type="button" onClick={() => setVisible(!visible)}>
                    {visible ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </label>
            )}

            {isLogin && (
              <div className="auth-options">
                <label className="remember"><input type="checkbox" /> Remember me</label>
                <Link to="/forgot-password">Forgot password?</Link>
              </div>
            )}

            <button className="primary-btn auth-submit" type="submit" disabled={busy}>
              {busy
                ? 'Please wait...'
                : isLogin
                  ? 'Sign in'
                  : isRegister
                    ? 'Create account'
                    : 'Send reset link'}
              {!busy && <ArrowRight size={16} />}
            </button>

            {notice && <div className="auth-notice" role="alert">{notice}</div>}
          </form>

          <div className="auth-switch">
            {isLogin ? (
              <>New to RuleWeave? <Link to="/register">Create an account</Link></>
            ) : isRegister ? (
              <>Already have an account? <Link to="/login">Sign in</Link></>
            ) : (
              <>Remembered your password? <Link to="/login">Back to sign in</Link></>
            )}
          </div>

          <div className="auth-security">
            <ShieldCheck size={14} /> Secure authentication · Your data stays yours
          </div>
        </div>
      </div>
    </div>
  );
}
