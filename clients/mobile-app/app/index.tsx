import { useState } from "react";
import { Alert, Button, SafeAreaView, ScrollView, Text, TextInput, View } from "react-native";

type JsonValue = Record<string, unknown>;

export default function HomeScreen() {
  const [apiBaseUrl, setApiBaseUrl] = useState("http://127.0.0.1:8765");
  const [output, setOutput] = useState("Ready");

  async function request(path: string) {
    try {
      const res = await fetch(`${apiBaseUrl}${path}`);
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      const data = (await res.json()) as JsonValue;
      setOutput(JSON.stringify(data, null, 2));
    } catch (error) {
      Alert.alert("Request failed", String(error));
    }
  }

  return (
    <SafeAreaView style={{ flex: 1 }}>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 12 }}>
        <Text style={{ fontSize: 20, fontWeight: "700" }}>hwdiscover Mobile</Text>
        <TextInput
          value={apiBaseUrl}
          onChangeText={setApiBaseUrl}
          autoCapitalize="none"
          autoCorrect={false}
          style={{ borderWidth: 1, borderColor: "#999", borderRadius: 8, padding: 10 }}
          placeholder="API Base URL"
        />
        <Button title="Check Health" onPress={() => request("/api/v1/health")} />
        <Button title="Platform Profile" onPress={() => request("/api/v1/platform-profile")} />
        <Button
          title="AI Diagnose"
          onPress={() =>
            request(
              "/api/v1/ai-assistant?prompt=diagnose%20runtime%20issues&goal=general&mode=balanced&external=true"
            )
          }
        />
        <View style={{ marginTop: 8 }}>
          <Text selectable style={{ fontFamily: "monospace", fontSize: 12 }}>
            {output}
          </Text>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
