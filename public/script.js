// JavaScript for AuctionScout frontend
document.addEventListener('DOMContentLoaded', function() {
    // Load auctions when the page loads
    loadAuctions();
    
    // Handle bid form submission
    const bidForm = document.getElementById('bidForm');
    if (bidForm) {
        bidForm.addEventListener('submit', function(e) {
            e.preventDefault();
            placeBid();
        });
    }
});

function loadAuctions() {
    // In a real application, this would fetch from the API
    console.log('Loading auctions...');
    
    // For demo purposes, we'll add some sample data
    const auctionList = document.getElementById('auctionList');
    if (auctionList) {
        auctionList.innerHTML = `
            <div class="auction-item">
                <h3>Antique Vase Collection</h3>
                <p>Starting bid: $500</p>
                <p>Time remaining: 2 days</p>
                <p>Current bid: $750</p>
            </div>
            <div class="auction-item">
                <h3>Classic Car Restoration</h3>
                <p>Starting bid: $2,000</p>
                <p>Time remaining: 5 days</p>
                <p>Current bid: $3,200</p>
            </div>
            <div class="auction-item">
                <h3>Art Collection</h3>
                <p>Starting bid: $1,000</p>
                <p>Time remaining: 3 days</p>
                <p>Current bid: $1,800</p>
            </div>
        `;
    }
}

function placeBid() {
    // Get form values
    const auctionId = document.getElementById('auctionId').value;
    const bidAmount = document.getElementById('bidAmount').value;
    
    // In a real application, this would send to the API
    console.log(`Placing bid of $${bidAmount} on auction ${auctionId}`);
    
    // Show confirmation message
    alert(`Bid placed successfully for auction ${auctionId} with amount $${bidAmount}`);
    
    // Reset form
    document.getElementById('bidForm').reset();
}