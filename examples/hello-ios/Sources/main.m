/*
 * SDK-free iOS sample matching `dsap init`.
 *
 * Build with: dsap build
 * The executable is linked against dev-ipa-code's TBD stubs. The resulting IPA
 * is unsigned; signing and device installation are separate steps.
 *
 * This sample uses manual reference counting (-fno-objc-arc).
 * alloc/init returns an object the caller owns (+1). Class properties such as
 * UIScreen.mainScreen and UIColor.whiteColor return non-owned (+0) objects.
 */

#import <UIKit/UIKit.h>
#import <Foundation/Foundation.h>

@interface AppDelegate : UIResponder <UIApplicationDelegate>
@property (nonatomic, retain) UIWindow *window;
@property (nonatomic, retain) UILabel *label;
@property (nonatomic, retain) UIButton *button;
@property (nonatomic, retain) UISwitch *toggle;
@property (nonatomic, retain) UISlider *slider;
@end

@implementation AppDelegate

- (BOOL)application:(UIApplication *)application
    didFinishLaunchingWithOptions:(NSDictionary *)launchOptions {
    (void)application;
    (void)launchOptions;

    CGRect bounds = [[UIScreen mainScreen] bounds];
    self.window = [[UIWindow alloc] initWithFrame:bounds];

    UIViewController *controller = [[UIViewController alloc] init];
    UIView *root = [[UIView alloc] initWithFrame:bounds];
    root.backgroundColor = [UIColor whiteColor];
    controller.view = root;

    UILabel *label = [[UILabel alloc] initWithFrame:CGRectMake(24.0, 120.0,
                                                               bounds.size.width - 48.0, 44.0)];
    label.text = @"Hello from Windows!";
    label.textColor = [UIColor blackColor];
    label.font = [UIFont boldSystemFontOfSize:24.0];
    label.textAlignment = NSTextAlignmentCenter;
    [root addSubview:label];
    self.label = label;

    UIButton *button = [UIButton buttonWithType:UIButtonTypeSystem];
    button.frame = CGRectMake(24.0, 190.0, bounds.size.width - 48.0, 44.0);
    [button setTitle:@"Tap me" forState:UIControlStateNormal];
    [root addSubview:button];
    self.button = button;

    UISwitch *toggle = [[UISwitch alloc] initWithFrame:CGRectMake(24.0, 250.0, 60.0, 32.0)];
    [root addSubview:toggle];
    self.toggle = toggle;

    UISlider *slider = [[UISlider alloc] initWithFrame:CGRectMake(24.0, 300.0,
                                                                  bounds.size.width - 48.0, 32.0)];
    slider.minimumValue = 0.0f;
    slider.maximumValue = 100.0f;
    slider.value = 50.0f;
    [root addSubview:slider];
    self.slider = slider;

    self.window.rootViewController = controller;
    [self.window makeKeyAndVisible];

    [root release];
    [controller release];
    return YES;
}

@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass([AppDelegate class]));
    }
}
