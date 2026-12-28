#include "StarterProfile.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "HAL/FileManager.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(F__NAME__StarterMigration, "__NAME__.Starter.SaveMigration",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool F__NAME__StarterMigration::RunTest(const FString&)
{
    int32 Seconds = 0;
    TestTrue(TEXT("Migrate minutes"), Starter::FProfile::Decode(
        TEXT("{\"format\":1,\"minutes\":7}"), Seconds) == Starter::ESlot::Ready);
    TestEqual(TEXT("Seven minutes"), Seconds, 420);
    TestTrue(TEXT("Refuse future format"), Starter::FProfile::Decode(
        TEXT("{\"format\":999}"), Seconds) == Starter::ESlot::Newer);
    TestTrue(TEXT("Reject a negative clock"), Starter::FProfile::Decode(
        TEXT("{\"format\":2,\"seconds\":-1}"), Seconds) == Starter::ESlot::Damaged);
    TestTrue(TEXT("Reject overflow"), Starter::FProfile::Decode(
        TEXT("{\"format\":1,\"minutes\":2147483647}"), Seconds) == Starter::ESlot::Damaged);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(F__NAME__StarterRecovery, "__NAME__.Starter.FileRecovery",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool F__NAME__StarterRecovery::RunTest(const FString&)
{
    const FString Root = FPaths::AutomationTransientDir() / TEXT("Starter") / FGuid::NewGuid().ToString();
    Starter::FProfile Profile;
    Profile.Slot = Root / TEXT("SaveGames/Smoke.sav");
    Profile.Settings = Root / TEXT("Config/Starter.json");
    int32 Seconds = 0;
    TestTrue(TEXT("Empty slot"), Profile.Read(Seconds) == Starter::ESlot::Empty);
    TestTrue(TEXT("First write"), Profile.Save(12));
    TestTrue(TEXT("Second write"), Profile.Save(20));
    TestTrue(TEXT("Load latest"), Profile.Read(Seconds) == Starter::ESlot::Ready && Seconds == 20);
    TestTrue(TEXT("Simulate torn write"), FFileHelper::SaveStringToFile(TEXT("{"), *Profile.Slot));
    TestTrue(TEXT("Recover backup"), Profile.Read(Seconds) == Starter::ESlot::Recovered && Seconds == 12);
    TestTrue(TEXT("Save recovered data"), Profile.Save(13));
    TestTrue(TEXT("Simulate future format"), FFileHelper::SaveStringToFile(TEXT("{\"format\":999}"), *Profile.Slot));
    TestFalse(TEXT("Protect newer data"), Profile.Save(0));
    TestTrue(TEXT("Keep future format"), Profile.Read(Seconds) == Starter::ESlot::Newer);
    Starter::FOptions Settings;
    Settings.Spanish = false;
    Settings.Contrast = true;
    Settings.TextPercent = 130;
    Settings.Fps = 30;
    TestTrue(TEXT("Save options"), Profile.SaveOptions(Settings));
    const auto ReadBack = Profile.ReadOptions();
    TestTrue(TEXT("Restore options"), !ReadBack.Spanish && ReadBack.Contrast && ReadBack.TextPercent == 130 && ReadBack.Fps == 30);
    IFileManager::Get().DeleteDirectory(*Root, false, true);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(F__NAME__StarterIsolation, "__NAME__.Starter.ProfileIsolation",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool F__NAME__StarterIsolation::RunTest(const FString&)
{
    const FString Run = FPaths::ConvertRelativePathToFull(FPaths::AutomationTransientDir()) / TEXT("sample-data/Logs/test");
    const FString Folder = Run / TEXT("Profile");
    const FString Earlier = Run / TEXT("Earlier");
    const FString Saved = Folder / TEXT("Saved");
    TestTrue(TEXT("Explicit profile"), Starter::FProfile::MatchesSandbox(Folder, Folder + TEXT("/"), Saved, TEXT("new")));
    TestTrue(TEXT("Copied old save"), Starter::FProfile::MatchesSandbox(Earlier, Earlier, Earlier / TEXT("Saved"), TEXT("previous")));
    TestFalse(TEXT("Never mix two profiles"), Starter::FProfile::MatchesSandbox(Folder, Earlier, Saved, TEXT("continue")));
    TestFalse(TEXT("Never redirect Saved"), Starter::FProfile::MatchesSandbox(Folder, Folder, Run, TEXT("new")));
    TestFalse(TEXT("No shared profile for migration"), Starter::FProfile::MatchesSandbox(Folder, Folder, Saved, TEXT("previous")));
    TestFalse(TEXT("Reject unknown mode"), Starter::FProfile::MatchesSandbox(Folder, Folder, Saved, TEXT("other")));
    return true;
}

#endif
