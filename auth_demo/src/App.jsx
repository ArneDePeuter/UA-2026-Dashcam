import { useAuth0 } from "@auth0/auth0-react";

function App() {
  const {
    isLoading,
    isAuthenticated,
    error,
    loginWithRedirect: login,
    logout: auth0Logout,
    user,
    getAccessTokenSilently,
  } = useAuth0();

  const signup = () =>
    login({ authorizationParams: { screen_hint: "signup" } });

  const logout = () =>
    auth0Logout({ logoutParams: { returnTo: window.location.origin } });

  const callApi = async () => {
    try {
      const accessToken = await getAccessTokenSilently();

      const res = await fetch("http://localhost/api/devices/", {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      });

      const data = await res.json();
      console.log(data);
    } catch (e) {
      console.error(e);
    }
  };

  if (isLoading) return "Loading...";

  console.log(user);

  return isAuthenticated ? (
    <>
      <img
        src={user?.picture}
        alt="profile"
        style={{ width: 50, height: 50, borderRadius: "50%" }}
      />
      <p>Logged in as {user?.nickname}</p>
      <button onClick={callApi}>Call API</button>
      <button onClick={logout}>Logout</button>
    </>
  ) : (
    <>
      {error && <p>Error: {error.message}</p>}
      <button onClick={signup}>Signup</button>
      <button onClick={login}>Login</button>
    </>
  );
}

export default App;