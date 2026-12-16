// Main entry point for AuctionScout frontend
console.log('AuctionScout frontend initialized');

// Import components
import { AuctionList } from './components/AuctionList';
import { BidForm } from './components/BidForm';

// Initialize the application
function init() {
  console.log('Initializing AuctionScout...');
  
  // Load auction data
  const auctionList = new AuctionList();
  auctionList.render();
  
  // Initialize bid form
  const bidForm = new BidForm();
  bidForm.init();
}

// Start the app when DOM is loaded
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}