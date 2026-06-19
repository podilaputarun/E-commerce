function searchProducts() {
    let query = document.getElementById("searchBox").value;

    fetch(`/search_ajax?q=${query}`)
        .then(res => res.json())
        .then(data => {
            let container = document.getElementById("productContainer");
            container.innerHTML = "";

            if (data.length === 0) {
                container.innerHTML = "<p>No products found</p>";
                return;
            }

            data.forEach(p => {
                container.innerHTML += `
                    <div class="product">
                        <img src="/static/images/${p.image}">
                        <h3>${p.name}</h3>
                        <p>₹${p.price}</p>
                        <a href="/add/${p.id}">Add to Cart</a>
                    </div>
                `;
            });
        });
}