import React, { useMemo, useState } from "react";
import { Image, SafeAreaView, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";

const API_BASE = "http://localhost:8000/api/v1";

function makeIdempotencyKey() {
  return `idem_${Date.now()}_${Math.random().toString(16).slice(2)}`;
}

export default function App() {
  const [phone, setPhone] = useState("+2348012345678");
  const [otp, setOtp] = useState("123456");
  const [accessToken, setAccessToken] = useState("");
  const [userId, setUserId] = useState("");
  const [status, setStatus] = useState("Not authenticated");
  const [wallets, setWallets] = useState([]);
  const [recipient, setRecipient] = useState("+2348099999999");
  const [amount, setAmount] = useState("10");

  const authHeaders = useMemo(() => {
    const h = { "content-type": "application/json" };
    if (accessToken) h.Authorization = `Bearer ${accessToken}`;
    return h;
  }, [accessToken]);

  const canUseApi = Boolean(accessToken);
  const canSend = useMemo(() => canUseApi && recipient && Number(amount) > 0, [canUseApi, recipient, amount]);

  async function requestOtp() {
    await fetch(`${API_BASE}/auth/request-otp`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ phone_number: phone }),
    });
    setStatus("OTP requested (dev: check backend OTP or use 123456 in development env)");
  }

  async function verifyOtp() {
    const res = await fetch(`${API_BASE}/auth/verify-otp`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ phone_number: phone, otp_code: otp }),
    });
    if (!res.ok) {
      setStatus("OTP verification failed");
      return;
    }
    const data = await res.json();
    setAccessToken(data.access_token);
    setUserId(data.user_id || "");
    setStatus("Authenticated with JWT");
  }

  async function loadMe() {
    const res = await fetch(`${API_BASE}/me`, { headers: authHeaders });
    const data = await res.json();
    setUserId(data.user_id || userId);
    setStatus(`Profile: ${data.phone_number} (${data.kyc_tier})`);
  }

  async function loadWallets() {
    const res = await fetch(`${API_BASE}/wallets`, { headers: authHeaders });
    const data = await res.json();
    setWallets(data);
  }

  async function sendTransfer() {
    const res = await fetch(`${API_BASE}/transfers/phone`, {
      method: "POST",
      headers: { ...authHeaders, "Idempotency-Key": makeIdempotencyKey() },
      body: JSON.stringify({ recipient_phone: recipient, asset: "USDT", amount: Number(amount) }),
    });
    const data = await res.json();
    setStatus(`Transfer ${data.status}`);
  }

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: "#090e1a" }}>
      <ScrollView contentContainerStyle={{ padding: 20, gap: 12 }}>
        <Text style={{ color: "white", fontSize: 22, fontWeight: "700" }}>Labubu Pay</Text>
        <Text style={{ color: "#99a1b3" }}>{status}</Text>
        {userId ? <Text style={{ color: "#7ae7c7", fontSize: 12 }}>{`user_id: ${userId}`}</Text> : null}

        <TextInput
          style={input}
          value={phone}
          onChangeText={setPhone}
          placeholder="Phone number"
          placeholderTextColor="#9da6b9"
        />
        <TextInput style={input} value={otp} onChangeText={setOtp} placeholder="OTP" placeholderTextColor="#9da6b9" />
        <Action title="Request OTP" onPress={requestOtp} />
        <Action title="Verify OTP" onPress={verifyOtp} />

        <Action title="GET /me (JWT)" onPress={loadMe} disabled={!canUseApi} />
        <Action title="Load Wallets" onPress={loadWallets} disabled={!canUseApi} />
        {wallets.map((w, i) => (
          <Text style={{ color: "white" }} key={i}>{`${w.chain}: ${w.address}`}</Text>
        ))}

        <TextInput
          style={input}
          value={recipient}
          onChangeText={setRecipient}
          placeholder="Recipient phone"
          placeholderTextColor="#9da6b9"
        />
        <TextInput
          style={input}
          value={amount}
          onChangeText={setAmount}
          placeholder="Amount"
          placeholderTextColor="#9da6b9"
        />
        <Action title="Send USDT" onPress={sendTransfer} disabled={!canSend} />
      </ScrollView>
    </SafeAreaView>
  );
}

function Action({ title, onPress, disabled }) {
  return (
    <TouchableOpacity
      style={{
        backgroundColor: disabled ? "#384055" : "#2f6fff",
        borderRadius: 10,
        paddingVertical: 12,
        paddingHorizontal: 14,
      }}
      onPress={onPress}
      disabled={disabled}
    >
      <Text style={{ color: "white", textAlign: "center", fontWeight: "600" }}>{title}</Text>
    </TouchableOpacity>
  );
}

const input = {
  borderWidth: 1,
  borderColor: "#2c3550",
  borderRadius: 10,
  padding: 12,
  color: "white",
  backgroundColor: "#11192b",
};
