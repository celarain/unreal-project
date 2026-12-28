#pragma once

#include "CoreMinimal.h"

namespace Starter
{
    enum class ESlot { Empty, Ready, Recovered, Newer, Damaged };

    struct FOptions
    {
        bool Spanish = true;
        bool Contrast = false;
        int32 TextPercent = 100;
        int32 Fps = 60;
    };

    // An explicit root keeps test profiles and the player's files separate.
    struct FProfile
    {
        FString Slot;
        FString Settings;
        FString Step;
        FString ExpectedVersion;

        bool Open();
        ESlot Read(int32& Seconds) const;
        bool Save(int32 Seconds) const;
        FOptions ReadOptions() const;
        bool SaveOptions(const FOptions& Options) const;

        static bool MatchesSandbox(FString Requested, FString UserDir, FString Saved, const FString& RequestedStep);
        static ESlot Decode(const FString& Text, int32& Seconds);
    };
}
