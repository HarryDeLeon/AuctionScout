// Main server file for AuctionScout
const express = require('express');
const app = express();
const port = process.env.PORT || 3000;

// Middleware
app.use(express.json());
app.use(express.static('public'));

// Routes
app.get('/', (req, res) => {
  res.sendFile(__dirname + '/public/index.html');
});

// Auction routes
app.get('/api/auctions', (req, res) => {
  // TODO: Implement auction retrieval logic
  res.json({ message: 'Auction data would be returned here' });
});

app.post('/api/auctions', (req, res) => {
  // TODO: Implement auction creation logic
  res.json({ message: 'Auction created successfully' });
});

// Start server
app.listen(port, () => {
  console.log(`AuctionScout server running at http://localhost:${port}`);
});

module.exports = app;