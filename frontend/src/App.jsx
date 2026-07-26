import { Routes, Route, Link } from "react-router-dom";
import Home from "./pages/Home.jsx";
import ShareReceive from "./pages/ShareReceive.jsx";
import SearchResults from "./pages/SearchResults.jsx";
import ProductDetail from "./pages/ProductDetail.jsx";
import Checkout from "./pages/Checkout.jsx";
import CreatorDashboard from "./pages/CreatorDashboard.jsx";
import CreatorCode from "./pages/CreatorCode.jsx";
import Wrapped from "./pages/Wrapped.jsx";
import ShopAnything from "./pages/ShopAnything.jsx";
import Login from "./pages/Login.jsx";
import { useUserStore } from "./state/userStore.jsx";

export default function App() {
  const { user, logout } = useUserStore();

  // Login gate: nothing else in the app renders until a customer is logged in
  // (so every action has a real, OTP-verified phone number behind it).
  if (!user) return <Login />;

  return (
    <div className="min-h-screen bg-white text-myntra-dark pb-16">
      <header className="sticky top-0 z-10 bg-white border-b border-gray-100 px-4 py-3 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2">
          <span className="text-xl font-black italic text-myntra-pink tracking-tight">Myntra</span>
          <span className="text-xs text-myntra-gray border-l border-gray-200 pl-2">Shoppable Anything</span>
        </Link>
        <nav className="flex items-center gap-4 text-sm text-myntra-gray">
          <Link to="/shop-anything" className="font-semibold text-myntra-pink">
            Shop Anything
          </Link>
          <Link to="/creator-dashboard">Creators</Link>
          <Link to="/wrapped">Wrapped</Link>
          <button
            onClick={logout}
            title={`${user.name} — log out`}
            className="w-7 h-7 rounded-full bg-myntra-pink/10 text-myntra-pink font-semibold text-xs"
          >
            {user.name?.[0]?.toUpperCase() || "U"}
          </button>
        </nav>
      </header>

      <main className="max-w-md mx-auto">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/shop-anything" element={<ShopAnything />} />
          <Route path="/share-receive" element={<ShareReceive />} />
          <Route path="/results" element={<SearchResults />} />
          <Route path="/product/:id" element={<ProductDetail />} />
          <Route path="/checkout/:id" element={<Checkout />} />
          <Route path="/creator-dashboard" element={<CreatorDashboard />} />
          <Route path="/creator-code" element={<CreatorCode />} />
          <Route path="/wrapped" element={<Wrapped />} />
        </Routes>
      </main>
    </div>
  );
}