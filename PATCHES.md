# Patches

> Generated from `patches-list.json` for **v1.101.0-candy-crush.1** (`candy-crush-options`)&nbsp;&nbsp;&middot;&nbsp;&nbsp;**17 patches** across **3 apps**&nbsp;&nbsp;&middot;&nbsp;&nbsp;back to [README](README.md)

---

## Blossom Blast Saga (com.king.blossomblast)

<img src="https://publicmetadata.co.uk/com.king.blossomblast" width="48" height="48" align="top" alt="">

**Supported versions:**

| 100.234.0.1 | 100.235.1.0 |
| :---: | :---: |

| Patch | Details |
|---|---|
| <a id="blossom-blast-saga-add-boosters"></a>[**Add boosters**](patches/src/main/kotlin/app/morphe/patches/blossomblast/misc/boosters/AddBoostersPatch.kt) | Tops up each booster to 999 every time the game starts. |
| <a id="blossom-blast-saga-add-extra-moves"></a>[**Add extra moves**](patches/src/main/kotlin/app/morphe/patches/blossomblast/misc/moves/AddExtraMovesPatch.kt) | Starts every level with five extra moves. |
| <a id="blossom-blast-saga-hide-ads"></a>[**Hide ads**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/ads/HideAdsPatch.kt) | Stops ad networks from starting and blocks rewarded and interstitial ads. |
| <a id="blossom-blast-saga-unlimited-lives"></a>[**Unlimited lives**](patches/src/main/kotlin/app/morphe/patches/blossomblast/misc/lives/UnlimitedLivesPatch.kt) | Gives unlimited lives for 24 hours every time the game starts. |
| <a id="blossom-blast-saga-unlock-booster-slots"></a>[**Unlock booster slots**](patches/src/main/kotlin/app/morphe/patches/blossomblast/misc/slots/UnlockBoosterSlotsPatch.kt) | Opens all booster slots from level 2. |

---

## Candy Crush Saga (com.king.candycrushsaga)

<img src="https://publicmetadata.co.uk/com.king.candycrushsaga" width="48" height="48" align="top" alt="">

**Supported versions:**

| 1.340.0.1 | 1.341.2.1 |
| :---: | :---: |

| Patch | Details |
|---|---|
| <a id="candy-crush-saga-add-boosters"></a>[**Add boosters**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/boosters/AddBoostersPatch.kt) | Adds a configurable quantity of each booster every time the game starts. A booster is usable from its usual level, or from the first level with Unlock booster slots.<br><sub>Options: Quantity per booster</sub> |
| <a id="candy-crush-saga-add-extra-moves"></a>[**Add extra moves**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/moves/AddExtraMovesPatch.kt) | Starts every level with extra moves. The number is configurable for Candy Crush Saga.<br><sub>Options: Extra moves per level</sub> |
| <a id="candy-crush-saga-disable-events"></a>[**Disable events**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/events/DisableEventsPatch.kt) | Turns off limited-time events such as races, quests and leagues. |
| <a id="candy-crush-saga-disable-notifications"></a>[**Disable notifications**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/notifications/DisableNotificationsPatch.kt) | Stops game reminders and the notification permission prompt. |
| <a id="candy-crush-saga-disable-tracking"></a>[**Disable tracking**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/tracking/DisableTrackingPatch.kt) | Stops AppsFlyer, Braze, Firebase Analytics and Google measurement from collecting data, and removes the advertising ID and install referrer permissions. Braze push and in-app messages stop too. |
| <a id="candy-crush-saga-hide-ads"></a>**Hide ads** | Stops ad networks from starting and blocks rewarded and interstitial ads. |
| <a id="candy-crush-saga-parked-app-for-android-auto"></a>[**Parked app for Android Auto**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/androidauto/ParkedAppPatch.kt) | Lists the game on the Android Auto car screen while parked. Requires Android 15 or newer. Android Auto needs Unknown sources turned on in its developer settings. |
| <a id="candy-crush-saga-remove-ad-offers"></a>[**Remove ad offers**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/ads/offers/RemoveAdOffersPatch.kt) | Removes offers to watch an ad for extra moves, lives or boosters. |
| <a id="candy-crush-saga-remove-offer-pop-ups"></a>[**Remove offer pop-ups**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/layout/popups/RemoveOfferPopupsPatch.kt) | Removes pop-ups selling bundles, passes and limited-time offers. |
| <a id="candy-crush-saga-remove-rating-prompts"></a>[**Remove rating prompts**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/rating/RemoveRatingPromptsPatch.kt) | Removes prompts asking to rate the game after a level. |
| <a id="candy-crush-saga-unlimited-lives"></a>[**Unlimited lives**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/lives/UnlimitedLivesPatch.kt) | Adds a configurable duration of unlimited lives every time the game starts.<br><sub>Options: Unlimited lives duration (hours)</sub> |
| <a id="candy-crush-saga-unlock-booster-slots"></a>[**Unlock booster slots**](patches/src/main/kotlin/app/morphe/patches/candycrushsaga/misc/slots/UnlockBoosterSlotsPatch.kt) | Unlocks all booster slots from the first level. |

---

## Candy Crush Soda Saga (com.king.candycrushsodasaga)

<img src="https://publicmetadata.co.uk/com.king.candycrushsodasaga" width="48" height="48" align="top" alt="">

**Supported versions:**

| 1.331.3 | 1.332.6 |
| :---: | :---: |

| Patch | Details |
|---|---|
| <a id="candy-crush-soda-saga-add-boosters"></a>**Add boosters** | Adds a configurable quantity of each booster every time the game starts. A booster is usable from its usual level, or from the first level with Unlock booster slots.<br><sub>Options: Quantity per booster</sub> |
| <a id="candy-crush-soda-saga-add-extra-moves"></a>**Add extra moves** | Starts every level with extra moves. The number is configurable for Candy Crush Saga.<br><sub>Options: Extra moves per level</sub> |
| <a id="candy-crush-soda-saga-disable-events"></a>**Disable events** | Turns off limited-time events such as races, quests and leagues. |
| <a id="candy-crush-soda-saga-disable-notifications"></a>**Disable notifications** | Stops game reminders and the notification permission prompt. |
| <a id="candy-crush-soda-saga-disable-tracking"></a>**Disable tracking** | Stops AppsFlyer, Braze, Firebase Analytics and Google measurement from collecting data, and removes the advertising ID and install referrer permissions. Braze push and in-app messages stop too. |
| <a id="candy-crush-soda-saga-hide-ads"></a>**Hide ads** | Stops ad networks from starting and blocks rewarded and interstitial ads. |
| <a id="candy-crush-soda-saga-parked-app-for-android-auto"></a>**Parked app for Android Auto** | Lists the game on the Android Auto car screen while parked. Requires Android 15 or newer. Android Auto needs Unknown sources turned on in its developer settings. |
| <a id="candy-crush-soda-saga-remove-ad-offers"></a>**Remove ad offers** | Removes offers to watch an ad for extra moves, lives or boosters. |
| <a id="candy-crush-soda-saga-remove-offer-pop-ups"></a>**Remove offer pop-ups** | Removes pop-ups selling bundles, passes and limited-time offers. |
| <a id="candy-crush-soda-saga-remove-rating-prompts"></a>**Remove rating prompts** | Removes prompts asking to rate the game after a level. |
| <a id="candy-crush-soda-saga-unlimited-lives"></a>**Unlimited lives** | Adds a configurable duration of unlimited lives every time the game starts.<br><sub>Options: Unlimited lives duration (hours)</sub> |
| <a id="candy-crush-soda-saga-unlock-booster-slots"></a>**Unlock booster slots** | Unlocks all booster slots from the first level. |

---

## Universal

| Patch | Details |
|---|---|
| <a id="universal-override-certificate-pinning"></a>[**Override certificate pinning**](patches/src/main/kotlin/app/morphe/patches/all/misc/network/OverrideCertificatePinningPatch.kt) | Lets a proxy inspect the app's network traffic. Requires the proxy's certificate installed on the device. |
