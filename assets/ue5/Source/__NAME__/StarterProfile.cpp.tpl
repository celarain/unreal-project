#include "StarterProfile.h"

#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformProcess.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace Starter
{
    static constexpr int32 CurrentFormat = 2;

    bool FProfile::MatchesSandbox(FString Requested, FString UserDir, FString Saved, const FString& RequestedStep)
    {
        if (Requested.IsEmpty() || UserDir.IsEmpty() || Saved.IsEmpty() || FPaths::IsRelative(Requested))
        {
            return false;
        }
        FPaths::NormalizeDirectoryName(Requested);
        FPaths::NormalizeDirectoryName(UserDir);
        FPaths::NormalizeDirectoryName(Saved);
        const FString Logs = FPaths::GetPath(FPaths::GetPath(Requested));
        return FPaths::IsSamePath(Requested, UserDir)
            && FPaths::IsSamePath(Saved, Requested / TEXT("Saved"))
            && FPaths::GetCleanFilename(Logs) == TEXT("Logs")
            && FPaths::GetPath(Logs).EndsWith(TEXT("-data"))
            && FPaths::GetCleanFilename(Requested) == (RequestedStep == TEXT("previous") ? TEXT("Earlier") : TEXT("Profile"))
            && (RequestedStep == TEXT("new") || RequestedStep == TEXT("continue") || RequestedStep == TEXT("previous"));
    }

    bool FProfile::Open()
    {
        const TCHAR* Args = FCommandLine::Get();
        const FString Line(Args);
        FString Saved = FPaths::ProjectSavedDir();
        const FString User = FPaths::CustomUserDirArgument();
        if (Line.Contains(TEXT("-UEProjectSmoke")) || Line.Contains(TEXT("-UEProfile")) || Line.Contains(TEXT("-UEExpectedVersion")))
        {
#if UE_BUILD_DEVELOPMENT && !WITH_EDITOR
            FString Requested;
            if (!FParse::Param(Args, TEXT("unattended")) || !FParse::Param(Args, TEXT("nosound"))
                || !FParse::Value(Args, TEXT("UEProjectSmoke="), Step)
                || !FParse::Value(Args, TEXT("UEProfile="), Requested)
                || !FParse::Value(Args, TEXT("UEExpectedVersion="), ExpectedVersion) || ExpectedVersion.IsEmpty()
                || !MatchesSandbox(Requested, User, Saved, Step))
            {
                return false;
            }
#else
            return false;
#endif
        }
        if (FApp::IsUnattended() && User.IsEmpty())
        {
            return false;
        }
        // Development players may otherwise write under a replaceable build directory.
        if (!GIsEditor && User.IsEmpty())
        {
            Saved = FPaths::Combine(FPlatformProcess::UserSettingsDir(), FApp::GetProjectName(), TEXT("Saved"));
        }
        Slot = Saved / TEXT("SaveGames") / (Step.IsEmpty() ? TEXT("Game.sav") : TEXT("Smoke.sav"));
        Settings = Saved / TEXT("Config/Starter.json");
        return true;
    }

    static TSharedPtr<FJsonObject> ParseObject(const FString& Text)
    {
        TSharedPtr<FJsonObject> Data;
        if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Data))
        {
            return nullptr;
        }
        return Data;
    }

    ESlot FProfile::Decode(const FString& Text, int32& Seconds)
    {
        const TSharedPtr<FJsonObject> Data = ParseObject(Text);
        int32 Format = 0;
        if (!Data || !Data->TryGetNumberField(TEXT("format"), Format) || Format < 1)
        {
            return ESlot::Damaged;
        }
        if (Format > CurrentFormat)
        {
            return ESlot::Newer;
        }
        // Format 1 stored minutes. Migrate on read, write the current schema only after a successful load.
        int32 Value = 0;
        const int32 Unit = Format == 1 ? 60 : 1;
        if (!Data->TryGetNumberField(Format == 1 ? TEXT("minutes") : TEXT("seconds"), Value)
            || Value < 0 || Value > MAX_int32 / Unit)
        {
            return ESlot::Damaged;
        }
        Seconds = Value * Unit;
        return ESlot::Ready;
    }

    static ESlot ReadFileState(const FString& Path, int32& Seconds)
    {
        if (!IFileManager::Get().FileExists(*Path))
        {
            return ESlot::Empty;
        }
        FString Text;
        return FFileHelper::LoadFileToString(Text, *Path) ? FProfile::Decode(Text, Seconds) : ESlot::Damaged;
    }

    ESlot FProfile::Read(int32& Seconds) const
    {
        const ESlot Main = ReadFileState(Slot, Seconds);
        if (Main == ESlot::Ready || Main == ESlot::Newer)
        {
            return Main;
        }
        const ESlot Backup = ReadFileState(Slot + TEXT(".bak"), Seconds);
        if (Backup == ESlot::Ready)
        {
            return ESlot::Recovered;
        }
        return Backup == ESlot::Empty ? Main : Backup;
    }

    static bool CommitFile(const FString& Path, const TSharedPtr<FJsonObject>& Data, bool bBackup)
    {
        FString Text;
        IFileManager& Files = IFileManager::Get();
        const FString Temp = Path + TEXT(".tmp");
        if (Path.IsEmpty() || !FJsonSerializer::Serialize(Data, TJsonWriterFactory<>::Create(&Text))
            || !Files.MakeDirectory(*FPaths::GetPath(Path), true)
            || !FFileHelper::SaveStringToFile(Text, *Temp, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {
            return false;
        }
        if (bBackup && Files.Copy(*(Path + TEXT(".bak")), *Path) != COPY_OK)
        {
            return false;
        }
        return Files.Move(*Path, *Temp, true);
    }

    bool FProfile::Save(int32 Seconds) const
    {
        int32 Existing = 0;
        const ESlot Current = Read(Existing);
        if (Seconds < 0 || Current == ESlot::Newer || Current == ESlot::Damaged)
        {
            return false;
        }
        const TSharedPtr<FJsonObject> Data = MakeShared<FJsonObject>();
        Data->SetNumberField(TEXT("format"), CurrentFormat);
        Data->SetNumberField(TEXT("seconds"), Seconds);
        return CommitFile(Slot, Data, Current == ESlot::Ready);
    }

    FOptions FProfile::ReadOptions() const
    {
        FOptions Result;
        Result.Spanish = FPlatformMisc::GetDefaultLanguage().StartsWith(TEXT("es"));
        FString Text;
        if (FFileHelper::LoadFileToString(Text, *Settings))
        {
            if (const TSharedPtr<FJsonObject> Data = ParseObject(Text))
            {
                Data->TryGetBoolField(TEXT("spanish"), Result.Spanish);
                Data->TryGetBoolField(TEXT("contrast"), Result.Contrast);
                int32 Number = 0;
                if (Data->TryGetNumberField(TEXT("size"), Number) && (Number == 100 || Number == 115 || Number == 130))
                {
                    Result.TextPercent = Number;
                }
                if (Data->TryGetNumberField(TEXT("fps"), Number) && (Number == 30 || Number == 60 || Number == 120))
                {
                    Result.Fps = Number;
                }
            }
        }
        return Result;
    }

    bool FProfile::SaveOptions(const FOptions& Options) const
    {
        const TSharedPtr<FJsonObject> Data = MakeShared<FJsonObject>();
        Data->SetBoolField(TEXT("spanish"), Options.Spanish);
        Data->SetBoolField(TEXT("contrast"), Options.Contrast);
        Data->SetNumberField(TEXT("size"), Options.TextPercent);
        Data->SetNumberField(TEXT("fps"), Options.Fps);
        return CommitFile(Settings, Data, IFileManager::Get().FileExists(*Settings));
    }
}
