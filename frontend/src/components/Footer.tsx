import React from "react";
import { Link } from "react-router-dom";
import { Mail, MapPin, Phone, Sprout } from "lucide-react";

export const Footer: React.FC = () => {
  return (
    <footer className="mt-16 border-t border-agri-100 bg-agri-950 text-slate-200">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 sm:grid-cols-2 sm:px-6 lg:grid-cols-4">
        <div>
          <div className="flex items-center gap-2 text-lg font-bold text-white">
            <Sprout className="h-5 w-5 text-agri-400" />
            <span>KrishiSetu Karnataka</span>
          </div>
          <p className="mt-3 text-sm leading-relaxed text-slate-400">
            Smart Farmer Market Linkage and Agricultural Price Prediction System using Machine Learning.
            Built with transparent government mandi data integration and direct farmer-buyer commerce.
          </p>
        </div>

        <div>
          <h4 className="text-sm font-semibold uppercase tracking-wider text-agri-300">Platform</h4>
          <ul className="mt-3 space-y-2 text-sm text-slate-300">
            <li><Link to="/catalogue" className="hover:text-white">Crop Catalogue</Link></li>
            <li><Link to="/market-prices" className="hover:text-white">Government Mandi Prices</Link></li>
            <li><Link to="/predictions" className="hover:text-white">ML Price Forecasts</Link></li>
            <li><Link to="/advisor" className="hover:text-white">Market Advisor &amp; Transport</Link></li>
            <li><Link to="/marketplace" className="hover:text-white">Direct Marketplace</Link></li>
          </ul>
        </div>

        <div>
          <h4 className="text-sm font-semibold uppercase tracking-wider text-agri-300">Data Integrity</h4>
          <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-400">
            <li>Currency: Indian Rupees (INR), Unit: INR / quintal</li>
            <li>Timezone: Asia/Kolkata (IST)</li>
            <li>Official Market Sources: AGMARKNET, data.gov.in, e-NAM</li>
            <li>Weather Context: Open-Meteo / Configurable Provider</li>
          </ul>
        </div>

        <div>
          <h4 className="text-sm font-semibold uppercase tracking-wider text-agri-300">Help &amp; Support</h4>
          <ul className="mt-3 space-y-2 text-sm text-slate-300">
            <li className="flex items-center gap-2">
              <MapPin className="h-4 w-4 text-agri-400" />
              <span>Bengaluru &amp; Statewide Karnataka APMCs</span>
            </li>
            <li className="flex items-center gap-2">
              <Phone className="h-4 w-4 text-agri-400" />
              <span>Kisan Helpdesk: 1800-180-1551 (India)</span>
            </li>
            <li className="flex items-center gap-2">
              <Mail className="h-4 w-4 text-agri-400" />
              <span>support@krishisetu-project.local</span>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-agri-900 py-4 text-center text-xs text-slate-500">
        Academic Major Project — Smart Farmer Market Linkage &amp; Agricultural Price Prediction System
      </div>
    </footer>
  );
};
