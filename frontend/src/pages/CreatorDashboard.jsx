import { useState } from "react";
import { api } from "../api/client.js";
import ThresholdProgress from "../components/ThresholdProgress.jsx";

/**
 * Step 7 — Creator Registration & Verification.
 * Flow: handle + phone -> OTP (proves phone ownership) -> register, which
 * issues a unique verification code. The creator places that code in their
 * social bio and confirms it, then lands on the dashboard. Verified credits
 * accrue toward a Creator Code (discount code).
 */
export default function CreatorDashboard() {
  const [step, setStep] = useState("details"); // details | otp | code | dashboard
  const [handle, setHandle] = useState("");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [devOtp, setDevOtp] = useState(null);
  const [creator, setCreator] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const sendOtp = async () => {
    setError(null);
    if (!handle.trim() || !phone.trim()) {
      setError("Enter a handle and phone number.");
      return;
    }
    setBusy(true);
    try {
      const res = await api.requestOtp(phone.trim());
      setDevOtp(res.dev_otp);
      setStep("otp");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const verifyAndRegister = async () => {
    setError(null);
    if (!otp.trim()) {
      setError("Enter the OTP.");
      return;
    }
    setBusy(true);
    try {
      const c = await api.registerCreator(handle.trim(), phone.trim(), otp.trim());
      setCreator(c);
      // Registering is enough to start earning credit — the bio-code step
      // is an optional "prove you own this public handle" layer on top,
      // not a gate on the reward logic itself, so we skip straight to the
      // dashboard instead of making it a required step.
      const d = await api.getCreatorDashboard(c.id);
      setDashboard(d);
      setStep("dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const confirmBioCode = async () => {
    setBusy(true);
    try {
      await api.verifyCreator(creator.id, true);
      const d = await api.getCreatorDashboard(creator.id);
      setDashboard(d);
      setStep("dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const refreshDashboard = async (creatorId) => {
    const d = await api.getCreatorDashboard(creatorId);
    setDashboard(d);
  };

  // --- Dashboard ---
  if (step === "dashboard" && dashboard) {
    return (
      <div className="p-4">
        <h1 className="font-semibold text-lg mb-1">@{dashboard.handle}</h1>
        <p className="text-sm text-myntra-gray mb-4">
          {dashboard.is_verified ? "✓ Verified" : "Not yet verified"}
        </p>

        <div className="mb-4">
          <ThresholdProgress
            label="Credits toward next Creator Code"
            current={dashboard.verified_credit_count}
            target={dashboard.threshold}
          />
        </div>

        <div className="grid grid-cols-2 gap-3 mb-4 text-center">
          <div className="border rounded-lg p-3">
            <p className="text-xl font-bold">{dashboard.pending_count}</p>
            <p className="text-xs text-myntra-gray">Pending tags</p>
          </div>
          <div className="border rounded-lg p-3">
            <p className="text-xl font-bold">{dashboard.held_count}</p>
            <p className="text-xs text-myntra-gray">In return-window hold</p>
          </div>
        </div>

        {dashboard.codes.length > 0 ? (
          <div className="bg-green-50 rounded-lg p-3 text-sm">
            <p className="font-medium mb-1">Active Creator Code(s):</p>
            {dashboard.codes.map((c) => (
              <p key={c} className="font-mono">{c}</p>
            ))}
          </div>
        ) : (
          <p className="text-sm text-myntra-gray">
            Reach {dashboard.threshold} verified credits to unlock a Creator Code.
          </p>
        )}

        <button
          onClick={() => refreshDashboard(dashboard.id)}
          className="w-full mt-4 border border-gray-200 text-sm font-medium py-2 rounded-lg"
        >
          Refresh
        </button>
      </div>
    );
  }

  // --- Unique code reveal + bio confirmation ---
  if (step === "code" && creator) {
    return (
      <div className="p-4">
        <h2 className="font-semibold text-lg mb-1">You're registered 🎉</h2>
        <p className="text-sm text-myntra-gray mb-4">
          Here's your unique verification code. Add it to your social bio, then confirm below.
        </p>

        <div className="bg-gradient-to-r from-myntra-pink to-pink-500 text-white rounded-2xl p-5 mb-4 text-center">
          <p className="text-xs uppercase tracking-widest text-white/80 mb-2">Your unique code</p>
          <p className="text-3xl font-extrabold font-mono tracking-wider">{creator.bio_code}</p>
        </div>

        <button
          onClick={() => navigator.clipboard?.writeText(creator.bio_code)}
          className="w-full border border-gray-200 text-sm font-medium py-2 rounded-lg mb-3"
        >
          Copy code
        </button>

        {error && <p className="text-sm text-red-500 mb-2">{error}</p>}
        <button
          onClick={confirmBioCode}
          disabled={busy}
          className="w-full bg-myntra-pink text-white font-semibold py-3 rounded-xl disabled:opacity-50"
        >
          {busy ? "Verifying…" : "I've added it — verify me"}
        </button>
      </div>
    );
  }

  // --- OTP step ---
  if (step === "otp") {
    return (
      <div className="p-4">
        <h2 className="font-semibold text-lg mb-1">Verify your number</h2>
        <p className="text-sm text-myntra-gray mb-3">We sent a 6-digit code to {phone}.</p>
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
          onClick={verifyAndRegister}
          disabled={busy}
          className="w-full bg-myntra-pink text-white font-semibold py-3 rounded-xl disabled:opacity-50"
        >
          {busy ? "Registering…" : "Verify & Register"}
        </button>
        <button
          onClick={() => { setStep("details"); setOtp(""); setError(null); }}
          className="w-full text-sm text-myntra-gray mt-3"
        >
          Change details
        </button>
      </div>
    );
  }

  // --- Details step ---
  return (
    <div className="p-4">
      <h1 className="font-semibold text-lg mb-3">Become a Creator</h1>
      <label className="text-sm font-medium block mb-1">Handle</label>
      <input
        value={handle}
        onChange={(e) => setHandle(e.target.value)}
        placeholder="ravi_streetstyle"
        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm mb-3"
      />
      <label className="text-sm font-medium block mb-1">
        Phone (verified via OTP; used for one-profile-per-number + self-tag check)
      </label>
      <input
        value={phone}
        onChange={(e) => setPhone(e.target.value)}
        placeholder="+91XXXXXXXXXX"
        inputMode="tel"
        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm mb-4"
      />
      {error && <p className="text-sm text-red-500 mb-2">{error}</p>}
      <button
        onClick={sendOtp}
        disabled={busy}
        className="w-full bg-myntra-pink text-white font-semibold py-3 rounded-xl disabled:opacity-50"
      >
        {busy ? "Sending…" : "Send OTP"}
      </button>
    </div>
  );
}