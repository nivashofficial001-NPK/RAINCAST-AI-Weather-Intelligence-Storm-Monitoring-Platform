import { create } from "zustand";
import type { LocationItem, NavSection } from "../types/weather";

export const DEFAULT_CHENNAI: LocationItem = {
  name: "Chennai",
  state: "Tamil Nadu",
  district: "Chennai",
  country: "India",
  latitude: 13.0827,
  longitude: 80.2707,
  imd_station_id: "43279",
};

interface AppState {
  activeSection: NavSection;
  selectedLocation: LocationItem;
  sidebarOpen: boolean;
  setActiveSection: (s: NavSection) => void;
  setSelectedLocation: (loc: LocationItem) => void;
  setSidebarOpen: (open: boolean) => void;
}

export const useAppStore = create<AppState>((set) => ({
  activeSection: "overview",
  selectedLocation: DEFAULT_CHENNAI,
  sidebarOpen: false,
  setActiveSection: (activeSection) => set({ activeSection, sidebarOpen: false }),
  setSelectedLocation: (selectedLocation) => set({ selectedLocation }),
  setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
}));
