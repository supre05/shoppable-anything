import { useState } from "react";
import { api } from "../api/client.js";
import { useUserStore } from "../state/userStore.jsx";

/**
 * Customer login gate shown before the app on first open.
 * Flow: name + phone -> OTP -> verify -> create/return user (setUser).
 * The verified phone is stored and later powers the self-tag check.
 */
export default function Login() {
  const { setUser } = useUserStore();
  const [step, setStep] = useState("details"); // details | otp
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [devOtp, setDevOtp] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const sendOtp = async () => {
    setError(null);
    if (!name.trim() || !phone.trim()) {
      setError("Enter your name and phone number.");
      return;
    }
    setBusy(true);
    try {
      const res = await api.requestOtp(phone.trim());
      setDevOtp(res.dev_otp); // demo only — no real SMS gateway
      setStep("otp");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const verifyAndLogin = async () => {
    setError(null);
    if (!otp.trim()) {
      setError("Enter the OTP.");
      return;
    }
    setBusy(true);
    try {
      const created = await api.createUser(name.trim(), phone.trim(), otp.trim());
      setUser(created);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-myntra-pink to-pink-500 text-white flex flex-col justify-center px-6">
      <div className="max-w-sm w-full mx-auto">
        <p className="text-2xl font-black italic tracking-tight mb-3">Myntra</p>
        <h1 className="text-3xl font-extrabold tracking-tight mb-1">Shoppable Anything</h1>
        <p className="text-white/80 mb-8">Screenshot any outfit. Shop it instantly.</p>

        <div className="bg-white text-myntra-dark rounded-2xl p-5 shadow-xl">
          {step === "details" ? (
            <>
              <h2 className="font-semibold text-lg mb-3">Log in to continue</h2>
              <label className="text-sm font-medium block mb-1">Your name</label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Aisha"
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm mb-3 outline-none focus:border-myntra-pink"
              />
              <label className="text-sm font-medium block mb-1">Phone number</label>
              <input
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+91XXXXXXXXXX"
                inputMode="tel"
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm mb-4 outline-none focus:border-myntra-pink"
              />
              {error && <p className="text-sm text-red-500 mb-2">{error}</p>}
              <button
                onClick={sendOtp}
                disabled={busy}
                className="w-full bg-myntra-pink text-white font-semibold py-3 rounded-xl disabled:opacity-50"
              >
                {busy ? "Sending…" : "Send OTP"}
              </button>
            </>
          ) : (
            <>
              <h2 className="font-semibold text-lg mb-1">Verify your number</h2>
              <p className="text-sm text-myntra-gray mb-3">
                We sent a 6-digit code to {phone}.
              </p>
              {devOtp && (
                <p className="text-xs bg-amber-50 text-amber-700 rounded-lg px-3 py-2 mb-3">
                  Demo mode (no SMS): your OTP is <span className="font-mono font-bold">{devOtp}</span>
                </p>
              )}
              <input
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                placeholder="Enter OTP"
                inputMode="numeric"
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm mb-4 tracking-[0.4em] text-center font-mono outline-none focus:border-myntra-pink"
              />
              {error && <p className="text-sm text-red-500 mb-2">{error}</p>}
              <button
                onClick={verifyAndLogin}
                disabled={busy}
                className="w-full bg-myntra-pink text-white font-semibold py-3 rounded-xl disabled:opacity-50"
              >
                {busy ? "Verifying…" : "Verify & Enter"}
              </button>
              <button
                onClick={() => { setStep("details"); setOtp(""); setError(null); }}
                className="w-full text-sm text-myntra-gray mt-3"
              >
                Change details
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}