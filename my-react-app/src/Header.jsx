import React, { useState } from 'react';
import { Menu, X } from 'lucide-react'; // Lucide icons (Vite-ready)

const Header = () => {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="bg-indigo-600 shadow-md px-4 py-3 flex justify-between items-center">
      <h1 className="text-xl font-bold text-white">Samarth</h1>

      {/* Hamburger / Close Button */}
      <button
        className="text-white md:hidden"
        onClick={() => setMenuOpen(!menuOpen)}
        aria-label="Toggle menu"
      >
        {menuOpen ? <X size={24} /> : <Menu size={24} />}
      </button>

      {/* Nav Links */}
      <nav
        className={`${
          menuOpen ? 'block' : 'hidden'
        } absolute top-14 left-0 w-full bg-indigo-600 border-t md:border-0 md:static md:w-auto md:flex md:items-center`}
      >
        <ul className="flex flex-col md:flex-row md:space-x-6 p-4 md:p-0 text-white">
          <li>
            <a href="#" className="hover:text-pink-300 block py-2">Home</a>
          </li>
          <li>
            <a href="#" className="hover:text-pink-300 block py-2">About</a>
          </li>
          <li>
            <a href="#" className="hover:text-pink-300 block py-2">Product Guides</a>
          </li>
          <li>
            <a href="#" className="hover:text-pink-300 block py-2">Webinars</a>
          </li>
          <li>
            <a href="#" className="hover:text-pink-300 block py-2">Contact Us</a>
          </li>
          <li>
            <a href="#" className="hover:text-pink-300 block py-2">Q&A</a>
          </li>
        </ul>
      </nav>
    </header>
  );
};

export default Header;
