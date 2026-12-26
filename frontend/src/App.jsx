
import { useState, useEffect } from "react";
import {
  Send,
  ShoppingBag,
  Sparkles,
  Utensils,
  Bot,
  User,
  LoaderCircle,
  CheckCircle,
  AlertCircle,
  Wrench
} from "lucide-react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8020";

function App() {
  const [message, setMessage] = useState("");

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hi! I'm Twiggy Genie. 🍽️ Tell me what you'd like to eat, and I'll help you find the perfect meal."
    }
  ]);

  const [token, setToken] = useState("");
  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [error, setError] = useState("");

  const [cart, setCart] = useState({
    items: [],
    total: 0
  });

  const [toolHistory, setToolHistory] = useState([]);
  const [orderPreview, setOrderPreview] = useState(null);
  const [completedOrder, setCompletedOrder] = useState(null);

  // Create demo user and get authentication token.
  useEffect(() => {
    const createDemoUser = async () => {
      try {
        setInitializing(true);
        setError("");

        const response = await fetch(`${API_URL}/api/eval/token`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            diet: "veg",
            allergens: [],
            city: "Bengaluru",
            budget: 5000
          })
        });

        if (!response.ok) {
          throw new Error("Unable to connect to backend.");
        }

        const data = await response.json();

        if (!data.token) {
          throw new Error("Authentication token was not returned.");
        }

        setToken(data.token);
      } catch (err) {
        console.error("Authentication error:", err);
        setError(err.message);
      } finally {
        setInitializing(false);
      }
    };

    createDemoUser();
  }, []);

  // Parse JSON strings and nested MCP responses.
  const parseValue = (value) => {
    if (typeof value === "string") {
      try {
        return JSON.parse(value);
      } catch {
        return null;
      }
    }

    return value;
  };

  // Find cart information in an MCP response.
  const parseCartResult = (value) => {
    value = parseValue(value);

    if (!value) return null;

    if (Array.isArray(value)) {
      for (const entry of value) {
        const parsed = parseCartResult(entry);
        if (parsed) return parsed;
      }

      return null;
    }

    if (typeof value === "object") {
      if (Array.isArray(value.items)) {
        return value;
      }

      for (const key of [
        "text",
        "cart",
        "result",
        "structuredContent",
        "content"
      ]) {
        if (value[key]) {
          const parsed = parseCartResult(value[key]);

          if (parsed) return parsed;
        }
      }
    }

    return null;
  };

  // Find confirmation information returned by preview_order.
  const findPreview = (value, depth = 0) => {
    if (!value || depth > 10) return null;

    value = parseValue(value);

    if (!value) return null;

    if (Array.isArray(value)) {
      for (const entry of value) {
        const found = findPreview(entry, depth + 1);

        if (found) return found;
      }

      return null;
    }

    if (typeof value === "object") {
      if (value.confirmation_id) {
        return value;
      }

      for (const key of [
        "text",
        "result",
        "structuredContent",
        "content",
        "confirmation",
        "preview"
      ]) {
        if (value[key]) {
          const found = findPreview(value[key], depth + 1);

          if (found) return found;
        }
      }
    }

    return null;
  };

  // Compare preview items with the current cart.
  const isSameCart = (previewItems, currentItems) => {
    if (!Array.isArray(previewItems) || !Array.isArray(currentItems)) {
      return false;
    }

    if (previewItems.length !== currentItems.length) {
      return false;
    }

    return previewItems.every((previewItem) => {
      const currentItem = currentItems.find(
        (item) => item.dish_id === previewItem.dish_id
      );

      return (
        currentItem &&
        Number(currentItem.quantity) === Number(previewItem.quantity) &&
        Number(currentItem.unit_price) === Number(previewItem.unit_price)
      );
    });
  };

  // Synchronize cart and preview from MCP tool results.
  const updateCartFromResults = (results) => {
    if (!Array.isArray(results)) return;

    console.log("MCP TOOL RESULTS:", results);

    // Detect successful cart mutations.
    const successfulMutation = results.some((entry) => {
      const toolName = entry.name || entry.tool;
      const toolResult = entry.result || entry;

      return (
        ["add_to_cart", "clear_cart"].includes(toolName) &&
        toolResult.is_error !== true
      );
    });

    // Clear old preview whenever the cart changes.
    if (successfulMutation) {
      console.log("CLEARING OLD ORDER PREVIEW");
      setOrderPreview(null);
    }

    // Detect successful clear_cart operation.
    const cartWasCleared = results.some((entry) => {
      const toolName = entry.name || entry.tool;
      const toolResult = entry.result || entry;

      return (
        toolName === "clear_cart" &&
        toolResult.is_error !== true
      );
    });

    // Immediately clear frontend cart.
    if (cartWasCleared) {
      console.log("CART CLEARED - UPDATING FRONTEND");

      setCart({
        items: [],
        total: 0
      });

      setOrderPreview(null);
    }

    // Process individual MCP tool results.
    for (const entry of results) {
      const toolName = entry.name || entry.tool;
      const toolResult = entry.result || entry;

      console.log("CHECKING TOOL:", toolName);
      console.log("TOOL ERROR:", toolResult.is_error);

      // Ignore failed tool operations.
      if (toolResult.is_error === true) {
        console.error("MCP tool error:", toolResult);
        continue;
      }

      // Do not process clear_cart as a cart response.
      if (toolName === "clear_cart") {
        continue;
      }

      // Update cart from cart-related tools.
      if (
        ["view_cart", "add_to_cart", "preview_order"].includes(toolName)
      ) {
        const parsedCart = parseCartResult(
          toolResult.content ||
          toolResult.structuredContent ||
          toolResult
        );

        if (parsedCart) {
          const updatedCart = {
            items: parsedCart.items,
            total: Number(parsedCart.total || 0)
          };

          setCart(updatedCart);

          console.log("CART UPDATED:", updatedCart);

          if (updatedCart.items.length === 0) {
            console.log("CART EMPTY - CLEARING PREVIEW");
            setOrderPreview(null);
          }
        }
      }

      // Only a fresh preview_order result can create a preview.
      if (toolName === "preview_order") {
        const preview = findPreview(
          toolResult.content ||
          toolResult.structuredContent ||
          toolResult
        );

        if (preview) {
          const previewTotal = Number(
            preview.total ??
            preview.cart?.total ??
            0
          );

          const newPreview = {
            confirmation_id: preview.confirmation_id,
            total: previewTotal,
            items:
              preview.items ||
              preview.cart?.items ||
              [],
            requires_additional_confirmation:
              preview.requires_additional_confirmation ??
              previewTotal > 2000,
            expires_in_seconds: preview.expires_in_seconds || 600
          };

          setOrderPreview(newPreview);

          console.log("FRESH ORDER PREVIEW CREATED:", newPreview);
        } else {
          console.warn(
            "Preview response did not contain confirmation_id."
          );

          setOrderPreview(null);
        }
      }
    }
  };

  // Send message to Gemini-powered backend.
  const sendMessage = async (customMessage = null) => {
    const userMessage = (
      customMessage !== null ? customMessage : message
    ).trim();

    if (!userMessage || loading || !token) return;

    setMessage("");
    setError("");
    setCompletedOrder(null);

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        text: userMessage
      }
    ]);

    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          message: userMessage
        })
      });

      const data = await response.json();

      console.log("CHAT API RESPONSE:", data);
      console.log("TOOL CALLS:", data.tool_calls);
      console.log("TOOL RESULTS:", data.tool_results);

      if (!response.ok) {
        throw new Error(
          data.detail || "Something went wrong. Please try again."
        );
      }

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: data.reply || "I couldn't generate a response."
        }
      ]);

      if (Array.isArray(data.tool_calls)) {
        setToolHistory((previous) => [
          ...previous,
          ...data.tool_calls
        ]);
      }

      updateCartFromResults(data.tool_results);

    } catch (err) {
      console.error("Chat error:", err);
      setError(err.message);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: "Sorry! I couldn't connect to the server. Please check that the backend is running."
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  // Explicitly confirm and place the order.
  const confirmOrder = async () => {
    if (
      !token ||
      !orderPreview?.confirmation_id ||
      checkoutLoading
    ) {
      return;
    }

    const orderTotal = Number(orderPreview.total || 0);

    const highValueOrder =
      orderPreview.requires_additional_confirmation === true ||
      orderTotal > 2000;

    const accepted = window.confirm(
      `Your order total is Rs. ${orderTotal}.\n\n` +
      (highValueOrder
        ? "This order exceeds Rs. 2,000. Do you want to continue?"
        : "Are you sure you want to confirm this order?")
    );

    if (!accepted) return;

    let additionalAccepted = false;

    if (highValueOrder) {
      additionalAccepted = window.confirm(
        `Additional confirmation required.\n\n` +
        `Your order total is Rs. ${orderTotal}.\n\n` +
        "Please confirm again if you want to continue."
      );

      if (!additionalAccepted) return;
    }

    setCheckoutLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/orders/place`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          confirmation_id: orderPreview.confirmation_id,
          explicitly_confirmed: true,
          additional_confirmation: additionalAccepted
        })
      });

      const data = await response.json();

      console.log("PLACE ORDER RESPONSE:", data);

      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.error ||
          "Unable to place the order."
        );
      }

      setCompletedOrder(data);
      setOrderPreview(null);

      setCart({
        items: [],
        total: 0
      });

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text:
            data.message ||
            `Your order has been placed successfully! Order ID: ${data.order_id}`
        }
      ]);

      setToolHistory((previous) => [
        ...previous,
        { name: "place_order" }
      ]);

    } catch (err) {
      console.error("Checkout error:", err);
      setError(err.message);
    } finally {
      setCheckoutLoading(false);
    }
  };

  const itemCount = cart.items.reduce(
    (sum, item) => sum + Number(item.quantity || 0),
    0
  );

  const total = Number(cart.total || 0);

  // Do not show a preview that no longer matches the cart.
  const previewIsCurrent =
    orderPreview &&
    cart.items.length > 0 &&
    isSameCart(orderPreview.items, cart.items) &&
    Number(orderPreview.total) === Number(cart.total);

  return (
    <div className="app">

      {/* Header */}
      <header className="navbar">
        <div className="brand">
          <div className="brand-icon">
            <Utensils size={22} />
          </div>

          <div>
            <h2>Twiggy Genie</h2>
            <span>Food ordering, powered by AI</span>
          </div>
        </div>

        <div className="online">
          <span />

          {initializing
            ? "Connecting..."
            : token
              ? "AI Assistant Online"
              : "Backend Offline"}
        </div>
      </header>

      <main className="layout">

        {/* Chat Section */}
        <section className="chat-section">

          <div className="chat-heading">
            <div>
              <h1>Your personal food assistant</h1>
              <p>Tell me what you're craving today.</p>
            </div>

            <Sparkles size={25} />
          </div>

          {/* Messages */}
          <div className="messages">
            {messages.map((item, index) => (
              <div
                className={`message ${item.role}`}
                key={index}
              >
                <div className="avatar">
                  {item.role === "assistant"
                    ? <Bot size={20} />
                    : <User size={20} />}
                </div>

                <div className="message-content">
                  {item.text}
                </div>
              </div>
            ))}

            {loading && (
              <div className="message assistant">
                <div className="avatar">
                  <Bot size={20} />
                </div>

                <div className="message-content typing">
                  <LoaderCircle
                    size={17}
                    className="spin"
                  />
                  Twiggy Genie is thinking...
                </div>
              </div>
            )}
          </div>

          {/* Suggestions */}
          <div className="suggestions">
            <button
              onClick={() => sendMessage("Find vegetarian food")}
              disabled={loading || !token}
            >
              🥗 Vegetarian food
            </button>

            <button
              onClick={() => sendMessage("Show my cart")}
              disabled={loading || !token}
            >
              🛒 View cart
            </button>

            <button
              onClick={() =>
                sendMessage("Find open restaurants in Bengaluru")
              }
              disabled={loading || !token}
            >
              📍 Find restaurants
            </button>
          </div>

          {/* Message Input */}
          <div className="input-area">
            <input
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  sendMessage();
                }
              }}
              placeholder={
                initializing
                  ? "Connecting to Twiggy Genie..."
                  : "Ask Twiggy Genie anything about food..."
              }
              disabled={initializing || !token || loading}
            />

            <button
              className="send-button"
              onClick={() => sendMessage()}
              disabled={
                initializing ||
                !token ||
                loading ||
                !message.trim()
              }
            >
              {loading
                ? <LoaderCircle size={19} className="spin" />
                : <Send size={19} />}
            </button>
          </div>

          {/* Error Message */}
          {error && (
            <p className="error-message">
              <AlertCircle size={16} />
              {error}
            </p>
          )}

          <p className="disclaimer">
            Twiggy Genie will always show your order preview before confirmation.
          </p>

          {/* MCP Tool Activity */}
          <div className="tool-activity">
            <h3>
              <Wrench size={17} />
              MCP Tool Activity
            </h3>

            {toolHistory.length === 0 ? (
              <p className="empty-tools">
                Tool calls will appear here when you chat.
              </p>
            ) : (
              toolHistory.map((tool, index) => (
                <div
                  className="tool-entry"
                  key={index}
                >
                  <CheckCircle size={15} />

                  <span>
                    {tool.name || tool.tool || "MCP tool"}
                  </span>
                </div>
              ))
            )}
          </div>
        </section>

        {/* Cart Section */}
        <aside className="cart-section">

          <div className="cart-heading">
            <h2>
              <ShoppingBag size={21} />
              Your Cart
            </h2>

            <span>{itemCount} items</span>
          </div>

          {/* Empty Cart */}
          {cart.items.length === 0 ? (
            <div className="empty-cart">
              <ShoppingBag size={35} />

              <h3>Your cart is empty</h3>

              <p>
                Ask Twiggy Genie to add something delicious!
              </p>
            </div>
          ) : (
            cart.items.map((item, index) => (
              <div
                className="cart-item"
                key={item.dish_id || index}
              >
                <div className="food-icon">
                  🍽️
                </div>

                <div className="food-details">
                  <h3>{item.name}</h3>

                  <p>
                    {item.restaurant || "Selected restaurant"}
                  </p>

                  <strong>
                    ₹{item.unit_price}
                  </strong>
                </div>

                <span className="quantity">
                  × {item.quantity}
                </span>
              </div>
            ))
          )}

          {/* Cart Total */}
          <div className="cart-total">
            <span>Total</span>
            <strong>₹{total}</strong>
          </div>

          <button
            className="preview-button"
            disabled={
              cart.items.length === 0 ||
              loading ||
              checkoutLoading ||
              !token
            }
            onClick={() => {
              console.log("PREVIEW BUTTON CLICKED");
              sendMessage("Preview my current order");
            }}
          >
            {loading ? "Preparing Preview..." : "Preview Order"}
          </button>

          {/* Order Preview Card */}
          {previewIsCurrent && (
            <div className="order-preview-card">
              <h3>
                <CheckCircle size={18} />
                Order Preview
              </h3>

              <p>Your order is ready for review.</p>

              {orderPreview.items?.map((item, index) => (
                <div
                  className="preview-item"
                  key={item.dish_id || index}
                >
                  <span>
                    {item.name} × {item.quantity}
                  </span>

                  <strong>
                    ₹{
                      item.subtotal ??
                      Number(item.unit_price || 0) *
                      Number(item.quantity || 0)
                    }
                  </strong>
                </div>
              ))}

              <div className="cart-total">
                <span>Order Total</span>
                <strong>₹{orderPreview.total}</strong>
              </div>

              {orderPreview.requires_additional_confirmation && (
                <p className="cart-note">
                  Additional confirmation is required for orders above ₹2,000.
                </p>
              )}

              <button
                className="preview-button"
                onClick={confirmOrder}
                disabled={checkoutLoading}
              >
                {checkoutLoading ? (
                  <>
                    <LoaderCircle size={17} className="spin" />
                    Processing...
                  </>
                ) : (
                  "Confirm Order"
                )}
              </button>

              <p className="cart-note">
                Your order will only be placed after you confirm.
              </p>
            </div>
          )}

          {/* Successful Order */}
          {completedOrder && (
            <div className="order-preview-card">
              <h3>
                <CheckCircle size={19} />
                Order Placed Successfully!
              </h3>

              <p>Your order has been created.</p>

              <p>
                <strong>Order ID:</strong>{" "}
                {completedOrder.order_id}
              </p>

              <p>
                <strong>Status:</strong>{" "}
                {completedOrder.status}
              </p>

              <p>
                <strong>Total:</strong>{" "}
                ₹{completedOrder.total}
              </p>
            </div>
          )}

          <p className="cart-note">
            Review your order before confirming. No order is placed automatically.
          </p>

        </aside>
      </main>
    </div>
  );
}

export default App;
